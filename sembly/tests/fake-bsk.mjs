#!/usr/bin/env node
// Stand-in for the BrowserSkill CLI in subprocess tests. Records calls in FAKE_BSK_LOG when set.
import { appendFileSync } from 'node:fs';

const args = process.argv.slice(2);
if (process.env.FAKE_BSK_LOG) appendFileSync(process.env.FAKE_BSK_LOG, JSON.stringify(args) + '\n');
const out = value => process.stdout.write(JSON.stringify(value));

const participant = { id: '1', name: 'Jamie', user: { email: 'jamie@example.com' } };
const data = {
  SemblyCliMe: { me: { id: '7', email: 'owner@example.com', fullName: 'Owner' } },
  SemblyCliSearch: { meetingsPaginated: { page: 1, pages: 1, hasNext: false, numObjects: 1, objects: [{
    id: '101', title: 'Pricing discussion', status: 'submitted', startedAt: '2026-10-14T15:00:00+00:00',
    finishedAt: '2026-10-14T15:30:00+00:00', searchCounter: 2, owner: { fullName: 'Owner' },
    accessItems: [{ email: 'jamie@example.com', user: null }], agentCall: { platform: 'GOOGLE_MEET' }, team: null,
    processingResults: { mainLanguage: 'ENGLISH', processedTranscribing: true, processedMeetingNotes: true },
  }] } },
  SemblyCliTranscript: {
    meeting: { id: '101', title: 'Pricing discussion', status: 'submitted', startedAt: '2026-10-14T15:00:00+00:00',
      finishedAt: '2026-10-14T15:30:00+00:00', owner: { fullName: 'Owner' }, processingResults: { mainLanguage: 'ENGLISH', processedTranscribing: true } },
    diarizationItems: [
      { id: 'a', startTime: 10, endTime: 13, word: 'Prepare pricing options.', isCrossTalk: false, participant, secondaryCrossTalkItems: [] },
      { id: 'b', startTime: 14, endTime: 17, word: 'Review them tomorrow.', isCrossTalk: false,
        participant: { id: '2', name: 'Alex', user: null }, secondaryCrossTalkItems: [] },
    ],
  },
};

const [command, subcommand] = args;
if (command === 'session' && subcommand === 'start') out({ session_id: 'fake' });
else if (command === 'session' && subcommand === 'stop') out({ failed: [] });
else if (command === 'open' || command === 'sync') out({ session_id: 'fake', context_id: 'ctx', url: 'https://webapp.sembly.ai/notes/home' });
else if (command === 'evaluate') {
  const payload = JSON.parse(args[1].match(/const payload = (.*);\n/)[1]);
  out({ ok: true, value: { status: 200, path: '/notes/home', body: { data: data[payload.operationName] } } });
} else {
  process.stderr.write(`fake bsk: unsupported ${args.join(' ')}\n`);
  process.exitCode = 2;
}
