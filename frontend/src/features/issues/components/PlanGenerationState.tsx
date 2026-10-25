import { AIWorkingState } from "../../../components/AIWorkingState";

export function PlanGenerationState({ source }: { source: "analysis" | "plan" }) {
  return <section className="section05-plan-generation" aria-label="Engineering plan generation in progress">
    <AIWorkingState heading="Preparing engineering plan" description={source === "analysis" ? "Turning the selected saved analysis into a reviewable task plan." : "Generating and saving a new immutable plan version."} detail="The request is locked to prevent duplicate generation. The saved plan appears only after the backend confirms it." />
    <div className="section05-generation-skeleton" aria-hidden="true">
      <div className="section05-skeleton"><i /><i /><i /></div>
      <div className="section05-skeleton"><i /><i /><i /><i /></div>
    </div>
  </section>;
}
