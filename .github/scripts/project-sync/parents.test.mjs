import { beforeEach, describe, it, mock } from 'node:test';
import { expect } from './expect.mjs';
import { onIssue } from './handlers.mjs';
import { hasSubIssues } from './parents.mjs';
import { createFake, moves, parentWith, setTo } from './fake-github.mjs';

let fake;

beforeEach(() => {
  fake = createFake();
  fake.statuses[82] = 'In progress';
});

const closed = (number) => ({ action: 'closed', issue: { number } });

describe('hasSubIssues', () => {
  it('is true only when the issue has at least one sub-issue', () => {
    expect(hasSubIssues({ sub_issues_summary: { total: 2, completed: 0 } })).toBe(true);
    expect(hasSubIssues({ sub_issues_summary: { total: 0, completed: 0 } })).toBe(false);
    expect(hasSubIssues({})).toBe(false);
  });
});

describe('onIssue closed', () => {
  it('moves the parent to Done when its last sub-issue is closed', async () => {
    fake.parents[83] = parentWith(82, 'CLOSED', 'CLOSED');
    await onIssue(fake.ctx, closed(83));
    expect(fake.calls).toContainEqual(setTo('Done'));
  });

  it('leaves the parent alone while a sub-issue is still open', async () => {
    fake.parents[83] = parentWith(82, 'CLOSED', 'OPEN');
    await onIssue(fake.ctx, closed(83));
    expect(moves(fake.calls)).toEqual([]);
  });

  it('moves the parent to Done when the last two sub-issues close together', async () => {
    fake.parents[83] = {
      ...parentWith(82, 'CLOSED', 'CLOSED', 'CLOSED'),
      subIssuesSummary: { total: 3, completed: 1 },
    };
    await onIssue(fake.ctx, closed(83));
    await onIssue(fake.ctx, closed(84));
    expect(fake.calls).toContainEqual(setTo('Done'));
  });

  it('never moves a parent to Done while a sub-issue is open', async () => {
    fake.parents[83] = {
      ...parentWith(82, 'CLOSED', 'CLOSED', 'OPEN'),
      subIssuesSummary: { total: 3, completed: 3 },
    };
    await onIssue(fake.ctx, closed(83));
    expect(moves(fake.calls)).toEqual([]);
  });

  it('logs the parent number with the closed and total counts it read', async () => {
    const write = mock.method(process.stdout, 'write', () => true);
    fake.parents[83] = parentWith(82, 'CLOSED', 'OPEN');
    await onIssue(fake.ctx, closed(83));
    expect(write.mock.calls.map((call) => call.arguments[0])).toContainEqual('parent #82: 1 of 2 sub-issues closed\n');
    write.mock.restore();
  });

  it('moves a parent in review to Done', async () => {
    fake.statuses[82] = 'In review';
    fake.parents[83] = parentWith(82, 'CLOSED', 'CLOSED');
    await onIssue(fake.ctx, closed(83));
    expect(fake.calls).toContainEqual(setTo('Done'));
  });

  it('does nothing for an issue without a parent', async () => {
    await onIssue(fake.ctx, closed(83));
    expect(fake.calls).toEqual([]);
  });

  it('ignores closed pull requests', async () => {
    fake.parents[83] = parentWith(82, 'CLOSED', 'CLOSED');
    await onIssue(fake.ctx, { action: 'closed', issue: { number: 83, pull_request: {} } });
    expect(fake.calls).toEqual([]);
  });
});
