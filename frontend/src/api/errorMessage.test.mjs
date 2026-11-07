import assert from "node:assert/strict";
import test from "node:test";
import axios from "axios";
import { classifyApiError, getApiErrorCode, shouldRetryQuery } from "./errorMessage.ts";

const responseError = (status, data = {}) => new axios.AxiosError("request failed", undefined, undefined, undefined, { status, data, statusText: "", headers: {}, config: { headers: {} } });

test("classifies offline, connectivity, timeout and permission errors independently", () => {
  assert.equal(classifyApiError(new Error("ignored"), "fallback", { online: false }).kind, "offline");
  assert.equal(classifyApiError(new axios.AxiosError("network"), "fallback", { online: true }).kind, "network");
  assert.equal(classifyApiError(new axios.AxiosError("timeout", "ECONNABORTED"), "fallback", { online: true }).kind, "timeout");
  assert.equal(classifyApiError(new axios.AxiosError("cancelled", "ERR_CANCELED"), "fallback", { online: true }).kind, "aborted");
  assert.equal(classifyApiError(responseError(403), "fallback", { online: true }).message, "You do not have permission to perform this action.");
});

test("preserves HTTP 402 provider billing detail", () => {
  const result = classifyApiError(responseError(402, { error: { message: "Gemini billing is required for this project." } }), "fallback", { online: true });
  assert.equal(result.kind, "billing");
  assert.equal(result.message, "Gemini billing is required for this project.");
  assert.equal(result.retryable, false);
});

test("automatic query retry is bounded to safe transient reads", () => {
  assert.equal(shouldRetryQuery(0, new axios.AxiosError("timeout", "ECONNABORTED")), true);
  assert.equal(shouldRetryQuery(1, new axios.AxiosError("timeout", "ECONNABORTED")), false);
  assert.equal(shouldRetryQuery(0, new axios.AxiosError("cancelled", "ERR_CANCELED")), false);
  assert.equal(shouldRetryQuery(0, responseError(403)), false);
  assert.equal(shouldRetryQuery(0, responseError(422, { detail: "Invalid state" })), false);
});

test("preserves stable backend error codes for explicit recovery actions", () => {
  const error = responseError(409, {
    error: {
      code: "GITHUB_CREDENTIAL_MIGRATION_REQUIRED",
      message: "Reconnect GitHub.",
    },
  });
  assert.equal(getApiErrorCode(error), "GITHUB_CREDENTIAL_MIGRATION_REQUIRED");
  assert.equal(getApiErrorCode(new Error("not axios")), null);
});
