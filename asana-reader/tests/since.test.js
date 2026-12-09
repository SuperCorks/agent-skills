/**
 * Unit tests for --since parsing and comment filtering
 */

const { describe, it } = require('node:test');
const assert = require('node:assert');
const { parseSince } = require('../lib/cli');
const { commentsSince } = require('../lib/normalizer');

describe('parseSince', () => {
  it('reads a bare date as UTC midnight', () => {
    assert.strictEqual(parseSince('2026-12-01'), '2026-12-01T00:00:00.000Z');
  });

  it('keeps the offset of a date-time', () => {
    assert.strictEqual(parseSince('2026-12-01T00:00:00-05:00'), '2026-12-01T05:00:00.000Z');
    assert.strictEqual(parseSince('2026-12-01T09:30:00Z'), '2026-12-01T09:30:00.000Z');
  });

  it('rejects a date-time without an offset, junk, and missing values', () => {
    assert.strictEqual(parseSince('2026-12-01T09:30:00'), null);
    assert.strictEqual(parseSince('yesterday'), null);
    assert.strictEqual(parseSince('2026-13-45'), null);
    assert.strictEqual(parseSince(true), null);
    assert.strictEqual(parseSince(undefined), null);
  });
});

describe('commentsSince', () => {
  const stories = [
    { gid: '3', text: 'late', created_at: '2026-12-03T10:00:00.000Z', created_by: { gid: 'u', name: 'Dana' } },
    { gid: '1', text: 'early', created_at: '2026-11-20T10:00:00.000Z', created_by: null },
    { gid: '2', text: 'on the boundary', created_at: '2026-12-01T00:00:00.000Z', created_by: null },
  ];

  it('keeps comments at or after the time, oldest first', () => {
    const result = commentsSince(stories, '2026-12-01T00:00:00.000Z');
    assert.deepStrictEqual(result.map(c => c.gid), ['2', '3']);
    assert.strictEqual(result[1].createdBy.name, 'Dana');
  });

  it('handles no comments', () => {
    assert.deepStrictEqual(commentsSince(undefined, '2026-12-01T00:00:00.000Z'), []);
  });
});

describe('parseSince edge cases', () => {
  it('rejects dates that would roll over', () => {
    assert.strictEqual(parseSince('2026-02-30'), null);
    assert.strictEqual(parseSince('2026-04-31'), null);
    assert.strictEqual(parseSince('2026-02-30T10:00:00Z'), null);
    assert.strictEqual(parseSince('2028-02-29'), '2028-02-29T00:00:00.000Z');
  });

  it('rejects non-ISO strings that Date.parse accepts', () => {
    assert.strictEqual(parseSince('1Z'), null);
    assert.strictEqual(parseSince('Dec 1 2026 10:00 +0000'), null);
    assert.strictEqual(parseSince('2026-12-01T25:00:00Z'), null);
  });

  it('accepts compact offsets and fractional seconds', () => {
    assert.strictEqual(parseSince('2026-12-01T00:00:00.5+0100'), '2026-11-30T23:00:00.500Z');
    assert.strictEqual(parseSince('2026-12-01T00:00Z'), '2026-12-01T00:00:00.000Z');
  });
});

describe('collectPages', () => {
  const { collectPages } = require('../lib/client');
  const pages = (count) => {
    const build = (n) => ({
      data: [`item-${n}`],
      _response: { next_page: n < count ? { offset: String(n) } : null },
      nextPage: async () => build(n + 1),
    });
    return build(1);
  };

  it('follows every page', async () => {
    const result = await collectPages(pages(3), 10);
    assert.deepStrictEqual(result, { items: ['item-1', 'item-2', 'item-3'], truncated: false });
  });

  it('stops at the page limit and reports truncation', async () => {
    const result = await collectPages(pages(3), 2);
    assert.deepStrictEqual(result, { items: ['item-1', 'item-2'], truncated: true });
  });

  it('is not truncated when the limit lands on the last page', async () => {
    const result = await collectPages(pages(2), 2);
    assert.strictEqual(result.truncated, false);
  });

  it('retries a rate-limited page from the same cursor', async () => {
    const calls = [];
    const waits = [];
    let failed = false;
    const second = { data: ['item-2'], _response: { next_page: null } };
    const first = {
      data: ['item-1'],
      _response: { next_page: { offset: 'a' } },
      nextPage: async () => {
        calls.push('a');
        if (!failed) {
          failed = true;
          const err = new Error('rate limited');
          err.status = 429;
          err.response = { headers: { 'retry-after': '7' } };
          throw err;
        }
        return second;
      },
    };
    const result = await collectPages(first, 10, { sleep: async (ms) => waits.push(ms) });
    assert.deepStrictEqual(result.items, ['item-1', 'item-2']);
    assert.deepStrictEqual(calls, ['a', 'a']);
    assert.deepStrictEqual(waits, [7000]);
  });

  it('gives up after the last try and passes other errors through', async () => {
    const { withRateLimitRetry } = require('../lib/client');
    let tries = 0;
    const limited = () => { tries += 1; const e = new Error('x'); e.status = 429; throw e; };
    await assert.rejects(withRateLimitRetry(limited, { tries: 3, sleep: async () => {} }), { status: 429 });
    assert.strictEqual(tries, 3);
    let other = 0;
    const broken = () => { other += 1; const e = new Error('y'); e.status = 500; throw e; };
    await assert.rejects(withRateLimitRetry(broken, { sleep: async () => {} }), { status: 500 });
    assert.strictEqual(other, 1);
  });
});
