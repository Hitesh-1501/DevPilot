import type { EngineeringTask, TaskComplexity } from "../api/engineeringPlanApi";

// Rough hour ranges per t-shirt size — not a precise estimate (the
// agent doesn't produce one), just enough to give a sense of scale.
// Values chosen so a single "medium" task lands near a half-day and a
// full plan of a few tasks lands in the "a day or two" range.
const COMPLEXITY_HOURS: Record<TaskComplexity, [number, number]> = {
  small: [1, 2],
  medium: [3, 5],
  large: [6, 10],
  x_large: [12, 20],
};

/** Sums each task's complexity into a rough total effort range,
 * e.g. "4 - 6 Hours". Derived client-side from real task data
 * (estimated_complexity) — not a field the backend returns directly. */
export function estimateEffortRange(tasks: EngineeringTask[]): string {
  if (tasks.length === 0) return "—";

  const [minTotal, maxTotal] = tasks.reduce(
    ([min, max], task) => {
      const [taskMin, taskMax] = COMPLEXITY_HOURS[task.estimated_complexity];
      return [min + taskMin, max + taskMax];
    },
    [0, 0],
  );

  if (minTotal >= 8 && maxTotal >= 8) {
    const minDays = Math.round((minTotal / 8) * 10) / 10;
    const maxDays = Math.round((maxTotal / 8) * 10) / 10;
    return `${minDays} - ${maxDays} Days`;
  }

  return `${minTotal} - ${maxTotal} Hours`;
}
