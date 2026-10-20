import { Sparkles } from "lucide-react";

export function PlanGenerationState({ source }: { source: "analysis" | "plan" }) {
  return <section className="section05-plan-generation" role="status" aria-live="polite" aria-label="Engineering plan generation in progress">
    <div className="section05-running">
      <span className="section05-spinner" aria-hidden="true" />
      <div>
        <strong>{source === "analysis" ? "Turning this analysis into an engineering plan…" : "Generating and saving a new plan version…"}</strong>
        <p>The request is locked to prevent duplicate generation. The saved plan will appear when processing completes.</p>
      </div>
      <Sparkles size={22} aria-hidden="true" />
    </div>
    <div className="section05-generation-skeleton" aria-hidden="true">
      <div className="section05-skeleton"><i /><i /><i /></div>
      <div className="section05-skeleton"><i /><i /><i /><i /></div>
    </div>
  </section>;
}
