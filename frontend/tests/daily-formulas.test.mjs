import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { countFields, patientDays } from "../lib/census.js";
import { entryReview, pressureChange } from "../lib/entry-workspace.mjs";

const cases = JSON.parse(readFileSync(new URL("../../backend/tests/daily_formula_cases.json", import.meta.url)));
for (const { id, input, expected } of cases) {
  test("daily PT and NB " + id, () => {
    for (const [group, other] of [["pt", "nb"], ["nb", "pt"]]) {
      const row = Object.fromEntries(countFields.map(key => [key, "0"]));
      for (const [key, value] of Object.entries(input)) row[group + "_" + key] = String(value);
      Object.assign(row, { [other + "_on"]: "51", [other + "_dead"]: "2", [other + "_ad"]: "8" });
      const { closing } = entryReview(row);
      assert.equal(closing[group], expected[4]);
      assert.equal(patientDays(row, group), expected[5]);
      assert.equal(closing[other], 49);
      assert.equal(patientDays(row, other), 57);
    }
  });
}

test("classification mismatch, over-capacity and negative closing only warn", () => {
  const row = Object.fromEntries(countFields.map(key => [key, 0]));
  const result = entryReview({ ...row, patient_type5: 3, patient_type1: 1, pt_on: 5, nb_send: 1, amount_bed: 2 });
  assert.equal(result.typeTotal, 4);
  assert.deepEqual(result.warnings.map(w => w.key), ["pt-beds", "nb", "types"]);
});

test("missing pressure, incomplete pairs and an explicit zero pair stay distinct", () => {
  const pair = (cases, days, baseline = null) => pressureChange({
    stage2_4_cases: cases, at_risk_patient_days: days
  }, baseline);
  const zero = { stage2_4_cases: 0, at_risk_patient_days: 0 };
  assert.equal(pair("", ""), undefined);
  assert.equal(pair("", 0), null);
  assert.equal(pair(1, ""), null);
  assert.equal(pair("", "", zero), null);
  assert.deepEqual(pair("0", "0"), zero);
  assert.equal(pair(0, "0", zero), undefined);
  assert.deepEqual(pair("1", "0", zero), { ...zero, stage2_4_cases: 1 });
});
