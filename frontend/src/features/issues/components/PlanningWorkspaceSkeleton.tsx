export function PlanningWorkspaceSkeleton({ label }: { label: string }) {
  return (
    <div className="section05-page section05-initial-skeleton" role="status" aria-live="polite" aria-label={label}>
      <span className="section05-initial-skeleton__breadcrumb" />
      <div className="section05-initial-skeleton__header"><span /><span /></div>
      <div className="section05-initial-skeleton__toolbar" />
      <div className="section05-initial-skeleton__grid"><section><i /><i /><i /></section><section><i /><i /><i /><i /></section></div>
      <p>{label}</p>
    </div>
  );
}
