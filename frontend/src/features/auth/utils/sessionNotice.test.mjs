import assert from "node:assert/strict";
import test from "node:test";
import { consumeSessionNotice, rememberSessionExpired, SESSION_EXPIRED_MESSAGE } from "./sessionNotice.ts";

const storage = () => {
  const values = new Map();
  return { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value), removeItem: (key) => values.delete(key) };
};

test("session expiry notice survives one redirect and is consumed once", () => {
  const target = storage();
  rememberSessionExpired(target);
  assert.equal(consumeSessionNotice(target), SESSION_EXPIRED_MESSAGE);
  assert.equal(consumeSessionNotice(target), null);
});
