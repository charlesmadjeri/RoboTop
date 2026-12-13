import { describe, it } from 'node:test';
import { expect } from './expect.mjs';
import { nextStatus } from './status.mjs';

describe('nextStatus', () => {
  it('moves an item forward', () => {
    expect(nextStatus('Backlog', 'Ready')).toBe('Ready');
    expect(nextStatus(null, 'In progress')).toBe('In progress');
  });

  it('never moves an item backward without force', () => {
    expect(nextStatus('In review', 'Ready')).toBeNull();
    expect(nextStatus('In progress', 'Ready')).toBeNull();
  });

  it('moves backward only when forced', () => {
    expect(nextStatus('In review', 'In progress', true)).toBe('In progress');
  });

  it('never moves a done item backward, even when forced', () => {
    expect(nextStatus('Done', 'In review', true)).toBeNull();
  });

  it('moves an item in review forward to Done', () => {
    expect(nextStatus('In review', 'Done')).toBe('Done');
  });

  it('does nothing when the status is already the target', () => {
    expect(nextStatus('Ready', 'Ready')).toBeNull();
  });

  it('rejects an unknown target status', () => {
    expect(() => nextStatus('Backlog', 'Blocked')).toThrow('Unknown status');
  });
});
