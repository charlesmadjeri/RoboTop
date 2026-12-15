import assert from 'node:assert/strict';
import { isDeepStrictEqual } from 'node:util';

const matchers = (actual) => ({
  toBe: (expected) => assert.strictEqual(actual, expected),
  toEqual: (expected) => assert.deepStrictEqual(actual, expected),
  toBeNull: () => assert.strictEqual(actual, null),
  toThrow: (message) => assert.throws(actual, { message: new RegExp(message) }),
  toContainEqual: (expected) => assert.ok(actual.some((item) => isDeepStrictEqual(item, expected))),
});

export function expect(actual) {
  return {
    ...matchers(actual),
    resolves: { toEqual: async (expected) => assert.deepStrictEqual(await actual, expected) },
    rejects: { toThrow: (message) => assert.rejects(actual, { message: new RegExp(message) }) },
  };
}
