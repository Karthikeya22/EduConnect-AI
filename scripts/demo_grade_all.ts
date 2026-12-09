/**
 * End-to-end grading check for the synthetic demo course (course 990000101).
 *
 * Ingests every demo assignment/discussion the way GradingHub does, grades every ungraded
 * submission through /api/grade, and checks each score against the quality band the
 * submission was written for. Exits non-zero on any request failure or out-of-band score.
 *
 * Needs: grading server on :5557 with EDUCONNECT_LOCAL_MOCK_GRADE=1, and in .env
 * VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, OPENROUTER_API_KEY.
 * Local only: mints a session for the given account via the service-role key (kept in memory).
 *
 *   npx tsx scripts/demo_grade_all.ts you@example.com [--only canvas-assign-3]
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createClient } from '@supabase/supabase-js';
import {
  DEMO_ASSIGNMENTS, DEMO_COURSE_ID, DEMO_DISCUSSIONS, DEMO_SUBMISSIONS, demoDiscussionEntries,
} from '../src/lib/demoCourse';

const API = process.env.GRADING_API_URL || 'http://127.0.0.1:5557';
const CONCURRENCY = 3;

// Band each submission was written to land in (see scripts/generate_demo_files.py).
type Band = 'strong' | 'mid' | 'weak';
const EXPECTED: Record<string, Record<string, Band>> = {
  'canvas-assign-1': { 'stu-1': 'strong', 'stu-13': 'strong', 'stu-2': 'mid', 'stu-3': 'weak', 'stu-4': 'weak', 'stu-5': 'weak' },
  'canvas-assign-2': { 'stu-7': 'strong', 'stu-1': 'strong', 'stu-14': 'mid', 'stu-8': 'weak', 'stu-9': 'weak' },
  'canvas-assign-3': { 'stu-9': 'strong', 'stu-10': 'strong', 'stu-13': 'mid', 'stu-11': 'weak', 'stu-12': 'weak' },
  'canvas-assign-4': { 'stu-1': 'strong', 'stu-2': 'strong', 'stu-6': 'weak', 'stu-3': 'weak' },
  // Posts under the prompt's 150-word minimum (stu-11, stu-9) cannot earn full substance credit.
  'disc-1': { 'stu-1': 'strong', 'stu-7': 'strong', 'stu-2': 'mid', 'stu-13': 'mid', 'stu-11': 'weak', 'stu-8': 'weak', 'stu-12': 'weak' },
  'disc-2': { 'stu-14': 'strong', 'stu-9': 'mid', 'stu-3': 'weak', 'stu-10': 'weak', 'stu-5': 'weak', 'stu-6': 'weak', 'stu-4': 'weak' },
};
const BANDS: Record<Band, [number, number]> = { strong: [0.8, 1], mid: [0.45, 0.92], weak: [0, 0.6] };
export const inBand = (pct: number, band: Band) => pct >= BANDS[band][0] && pct <= BANDS[band][1];

function loadEnv(): Record<string, string> {
  const env: Record<string, string> = {};
  for (const line of readFileSync('.env', 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (m) env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
  return env;
}

async function mintAccessToken(env: Record<string, string>, email: string): Promise<string> {
  const admin = createClient(env.VITE_SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY, { auth: { persistSession: false } });
  const { data: link, error } = await admin.auth.admin.generateLink({ type: 'magiclink', email });
  if (error || !link?.properties?.hashed_token) throw new Error(`generateLink failed: ${error?.message}`);
  const anon = createClient(env.VITE_SUPABASE_URL, env.VITE_SUPABASE_ANON_KEY, { auth: { persistSession: false } });
  const { data, error: otpErr } = await anon.auth.verifyOtp({ type: 'magiclink', token_hash: link.properties.hashed_token });
  if (otpErr || !data.session) throw new Error(`verifyOtp failed: ${otpErr?.message}`);
  return data.session.access_token;
}

const rubricForIngest = (rubric: any[]) => rubric.map((r) => ({
  criterion_id: r.id,
  title: r.description,
  description: [r.long_description, ...r.ratings.map((rt: any) => `${rt.points} pts — ${rt.description} — ${rt.long_description}`)].join('\n'),
  max_score: r.points,
  dimension: 'content',
  ratings: r.ratings,
}));

type Item = { id: string; name: string; description: string; points: number; rubric: any[] };
type Job = { item: Item; studentId: string; name: string; text: string; files: { url: string; filename: string }[] };

function buildJobs(only?: string): { items: Item[]; jobs: Job[] } {
  const items: Item[] = [
    ...DEMO_ASSIGNMENTS.map((a: any) => ({ id: a.id, name: a.name, description: a.description, points: a.points_possible, rubric: a.rubric })),
    ...DEMO_DISCUSSIONS.map((d: any) => ({ id: d.id, name: d.title, description: d.message, points: d.points_possible, rubric: d.rubric })),
  ].filter((i) => !only || i.id === only);
  const jobs: Job[] = [];
  for (const item of items) {
    if (item.id.startsWith('disc-')) {
      // One job per poster: their initial post plus their replies, like a Canvas discussion submission.
      const byUser = new Map<string, { name: string; parts: string[] }>();
      const walk = (entries: any[]) => entries.forEach((e) => {
        const cur = byUser.get(e.user_id) || { name: e.user_name, parts: [] };
        cur.parts.push(e.message);
        byUser.set(e.user_id, cur);
        walk(e.replies || []);
      });
      walk(demoDiscussionEntries(item.id));
      for (const [studentId, v] of byUser) jobs.push({ item, studentId, name: v.name, text: v.parts.join('\n<hr/>\n'), files: [] });
    } else {
      for (const s of DEMO_SUBMISSIONS.filter((x: any) => x.assignment_id === item.id && x.submitted_at && x.score === null)) {
        jobs.push({
          item, studentId: s.user_id, name: s.user.short_name, text: s.body || '',
          files: s.attachments.map((a: any) => ({ url: a.url, filename: a.filename })),
        });
      }
    }
  }
  return { items, jobs };
}

const totalOf = (d: any): [number, number] | null => {
  const score = d?.total;
  const max = d?.total_max;
  return typeof score === 'number' && typeof max === 'number' && max > 0 ? [score, max] : null;
};

async function main() {
  const email = process.argv[2];
  const onlyIdx = process.argv.indexOf('--only');
  const only = onlyIdx > 0 ? process.argv[onlyIdx + 1] : undefined;
  if (!email || email.startsWith('--')) throw new Error('Usage: npx tsx scripts/demo_grade_all.ts you@example.com [--only <assignment id>]');

  const env = loadEnv();
  const headers = {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${await mintAccessToken(env, email)}`,
    'X-LLM-Provider': 'openrouter',
    'X-LLM-Api-Key': env.OPENROUTER_API_KEY,
  };
  const course_id = String(DEMO_COURSE_ID);
  const { items, jobs } = buildJobs(only);

  for (const item of items) {
    const res = await fetch(`${API}/api/ingest`, {
      method: 'POST', headers,
      body: JSON.stringify({ assignment_id: item.id, course_id, course_material_text: item.description, rubric_criteria: rubricForIngest(item.rubric) }),
    });
    const body = await res.text();
    console.log(`ingest ${item.id}: ${res.status}${res.ok ? '' : ' ' + body.slice(0, 200)}`);
    if (!res.ok) process.exitCode = 1;
  }

  const results: any[] = [];
  const run = async (job: Job) => {
    const t0 = Date.now();
    const row: any = { assignment: job.item.id, student: job.name, studentId: job.studentId, expected: EXPECTED[job.item.id]?.[job.studentId] };
    try {
      const res = await fetch(`${API}/api/grade`, {
        method: 'POST', headers,
        body: JSON.stringify({
          assignment_id: job.item.id, course_id, student_id: job.studentId,
          submission_text: job.text, ...(job.files.length ? { file_urls: job.files } : {}),
          assignment_name: job.item.name, assignment_description: job.item.description,
          rubric_ratings: job.item.rubric.map((r) => ({ criterion_id: r.id, title: r.description, ratings: r.ratings })),
          points_possible: job.item.points, moe: false,
        }),
      });
      const data: any = await res.json().catch(() => ({}));
      row.status = res.status;
      row.seconds = Math.round((Date.now() - t0) / 1000);
      const total = totalOf(data);
      if (!res.ok || !total) {
        row.error = (data?.error || data?.message || JSON.stringify(data)).toString().slice(0, 300);
        row.keys = Object.keys(data || {}).slice(0, 25);
      } else {
        [row.score, row.max] = total;
        row.pct = Math.round((row.score / row.max) * 100) / 100;
        row.ok = row.expected ? inBand(row.pct, row.expected) : true;
        row.flagForHuman = data.flag_for_human;
        row.confidence = data.overall_confidence;
        row.criteria = (data.criteria_verdicts || []).map((v: any) => `${v.criterion_name}: ${v.score}/${v.max_score}`);
      }
    } catch (e: any) {
      row.error = String(e?.message || e);
    }
    results.push(row);
    const tag = row.error ? 'ERROR' : row.ok ? 'ok   ' : 'BAND?';
    console.log(`${tag} ${row.assignment.padEnd(16)} ${row.student.padEnd(16)} ${row.error ? row.error : `${row.score}/${row.max} (${Math.round(row.pct * 100)}%) expected ${row.expected}`} ${row.seconds ?? ''}s`);
  };

  const queue = [...jobs];
  await Promise.all(Array.from({ length: CONCURRENCY }, async () => { while (queue.length) await run(queue.shift()!); }));

  const errors = results.filter((r) => r.error).length;
  const offBand = results.filter((r) => !r.error && !r.ok).length;
  console.log(`\n${results.length} graded · ${errors} errors · ${offBand} outside expected band`);
  mkdirSync('tmp', { recursive: true });
  writeFileSync('tmp/demo_grade_report.json', JSON.stringify(results, null, 2));
  if (errors || offBand) process.exitCode = 1;
}

if (process.argv[1]?.endsWith('demo_grade_all.ts')) {
  main().catch((e) => { console.error(e.message || e); process.exit(1); });
}
