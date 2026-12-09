#!/usr/bin/env node
/**
 * List an Asana project's tasks modified since a time, optionally with the comments posted since then
 */

const { parseArgs, parseSince, printHelp, outputJson, outputError } = require('../lib/cli');
const { SkillError } = require('../lib/errors');
const { requireAsanaSDK } = require('../lib/deps');
const { parseAccounts, resolveAccount } = require('../lib/accounts');
const { createClient, getTasksModifiedSince, getTaskCommentPages } = require('../lib/client');
const { normalizeTask, commentsSince } = require('../lib/normalizer');

const HELP = `
List an Asana project's tasks modified since a time.

Usage:
  node scripts/list-project-tasks.js --project <gid> --since <when> [options]

Options:
  --project <gid>       Project GID (required)
  --since <when>        ISO date-time with an offset (2026-12-01T00:00:00-05:00) or a
                        YYYY-MM-DD date read as UTC midnight (required)
  --comments            Also fetch each task's comments posted since then (5 tasks at a time)
  --max-pages <n>       Stop after n pages of 100 tasks (default 10)
  --max-comment-pages <n>
                        Stop after n pages of 100 stories per task (default 20)
  --account <name>      Account name from ASANA_ACCOUNTS (required if multiple)
  --help                Show this help message

A task counts as modified when its fields, assignment, completion, projects or comments change.

Output:
  JSON object containing:
  - metadata: fetch time, account, project, since, truncated (true when --max-pages stopped the
    task list early or a task's comments hit --max-comment-pages)
  - tasks: tasks sorted by modifiedAt (newest first), each with comments when --comments is set
    (and commentsTruncated when that task's comments hit their page limit)

Subtasks are not listed; read them with read-task.js.

Example:
  node scripts/list-project-tasks.js --project 1234567890 --since 2026-12-01 --comments --account work
`;

function positiveInteger(value, name, fallback) {
  if (value === undefined) return fallback;
  if (typeof value !== 'string' || !/^\d+$/.test(value) || Number(value) < 1) {
    throw new SkillError('ASANA_ARGUMENT_INVALID', `${name} must be a positive integer`);
  }
  return Number(value);
}

async function main() {
  const args = parseArgs();
  if (args.help) {
    printHelp(HELP);
  }
  if (!args.project || args.project === true) {
    throw new SkillError('ASANA_ARGUMENT_INVALID', '--project <gid> is required');
  }
  const since = parseSince(args.since);
  if (!since) {
    throw new SkillError(
      'ASANA_ARGUMENT_INVALID',
      '--since must be YYYY-MM-DD or an ISO date-time with an offset',
    );
  }
  const maxPages = positiveInteger(args.maxPages, '--max-pages', 10);
  const maxCommentPages = positiveInteger(args.maxCommentPages, '--max-comment-pages', 20);

  const asana = requireAsanaSDK();
  const accounts = parseAccounts(process.env.ASANA_ACCOUNTS);
  const { name: accountName, token } = resolveAccount(accounts, args.account);
  const client = createClient(asana, token);

  const { tasks, truncated: tasksTruncated } = await getTasksModifiedSince(
    client,
    String(args.project),
    since,
    { maxPages },
  );

  const output = tasks.map(normalizeTask);
  let truncated = tasksTruncated;
  if (args.comments) {
    let next = 0;
    const worker = async () => {
      while (next < tasks.length) {
        const index = next;
        next += 1;
        const { comments, truncated: commentsTruncated } = await getTaskCommentPages(
          client, tasks[index].gid, { maxPages: maxCommentPages },
        );
        output[index].comments = commentsSince(comments, since);
        if (commentsTruncated) {
          output[index].commentsTruncated = true;
          truncated = true;
        }
      }
    };
    await Promise.all(Array.from({ length: Math.min(5, tasks.length) }, worker));
  }
  output.sort((a, b) => (Date.parse(b.modifiedAt) || 0) - (Date.parse(a.modifiedAt) || 0));

  outputJson({
    metadata: {
      fetchedAt: new Date().toISOString(),
      account: accountName,
      project: String(args.project),
      since,
      truncated,
    },
    tasks: output,
  });
}

main().catch(outputError);
