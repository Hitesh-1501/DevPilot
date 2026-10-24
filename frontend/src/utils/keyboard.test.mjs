import assert from "node:assert/strict";
import test from "node:test";
import { rovingIndexForKey, wrappedTabIndex } from "./keyboard.ts";

test("account menu and settings tab keys wrap predictably", () => {
  assert.equal(rovingIndexForKey(0, "ArrowLeft", 2), 1);
  assert.equal(rovingIndexForKey(1, "ArrowDown", 2), 0);
  assert.equal(rovingIndexForKey(1, "Home", 2), 0);
  assert.equal(rovingIndexForKey(0, "End", 2), 1);
  assert.equal(rovingIndexForKey(0, "Enter", 2), null);
});

test("drawer and approval dialog tab trapping wraps at both boundaries", () => {
  assert.equal(wrappedTabIndex(0, 4, true), 3);
  assert.equal(wrappedTabIndex(3, 4, false), 0);
  assert.equal(wrappedTabIndex(1, 4, false), null);
});
