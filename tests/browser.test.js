import test from "node:test";
import assert from "node:assert/strict";
import {compare, usernameKey} from "../static/matching.js";
const none = Array(128).fill(0);
function displaced(amount) { const vector = [...none]; vector[0] = amount; return vector; }
test("exact match and confidence labels", () => {
  assert.deepEqual(compare(none, none), {distance:0, matched:true, confidence:"High"});
  assert.equal(compare(none, displaced(0.5)).confidence, "Medium");
  assert.equal(compare(none, displaced(0.6)).matched, true);
  assert.equal(compare(none, displaced(0.61)).matched, false);
});
test("invalid descriptors and usernames rejected", () => {
  assert.throws(() => compare([1], none));
  assert.throws(() => compare(displaced(Infinity), none));
  assert.throws(() => usernameKey("a/b"));
  assert.equal(usernameKey("Kanishka"), "facekey.profile.v1.kanishka");
});
