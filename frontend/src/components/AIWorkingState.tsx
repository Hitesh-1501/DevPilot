import { BrainCircuit, Sparkles } from "lucide-react";
import "../styles/ai-working-state.css";

interface AIWorkingStateProps {
  heading: string;
  description: string;
  detail?: string;
  compact?: boolean;
}

export function AIWorkingState({ heading, description, detail, compact = false }: AIWorkingStateProps) {
  return (
    <section className={`ai-working-state${compact ? " ai-working-state--compact" : ""}`} role="status" aria-live="polite" aria-busy="true">
      <div className="ai-working-state__visual" aria-hidden="true">
        <span className="ai-working-state__orbit"><Sparkles size={15} /></span>
        <BrainCircuit size={compact ? 25 : 32} />
      </div>
      <div className="ai-working-state__copy">
        <strong>{heading}</strong>
        <p>{description}</p>
        {detail && <small>{detail}</small>}
      </div>
      <span className="ai-working-state__progress" aria-hidden="true"><i /></span>
    </section>
  );
}
