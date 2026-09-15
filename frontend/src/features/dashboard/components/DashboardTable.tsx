interface Row {
  a: string;
  b: string;
  status: string;
  date: string;
  tone: "green" | "blue" | "amber" | "red";
}

const issueRows: Row[] = [
  { a: "Login crash on submit", b: "DevPilot", status: "Analyzed", date: "2 hours ago", tone: "green" },
  { a: "Payment API failure", b: "DevPilot", status: "Open", date: "5 hours ago", tone: "blue" },
  { a: "UI alignment broken", b: "Android-App", status: "Open", date: "1 day ago", tone: "blue" },
  { a: "Data not saving", b: "Portfolio", status: "Analyzed", date: "2 days ago", tone: "green" },
  { a: "Build workflow error", b: "DevPilot", status: "In Progress", date: "2 days ago", tone: "amber" },
];

const aiRows: Row[] = [
  { a: "DevPilot", b: "Login crash on submit", status: "Completed", date: "2 hours ago", tone: "green" },
  { a: "DevPilot", b: "Payment API failure", status: "Running", date: "5 hours ago", tone: "blue" },
  { a: "Android-App", b: "UI alignment broken", status: "Completed", date: "1 day ago", tone: "green" },
  { a: "Portfolio", b: "Data not saving", status: "Failed", date: "2 days ago", tone: "red" },
];

function Table({
  title,
  rows,
  headers,
  onViewAll,
}: {
  title: string;
  rows: Row[];
  headers: string[];
  onViewAll?: () => void;
}) {
  return (
    <section className="dashboard-panel dashboard-table-panel">
      <div className="dashboard-panel__heading">
        <h2>{title}</h2>
        <button type="button" onClick={onViewAll}>View all <span>→</span></button>
      </div>
      <div className="dashboard-table-wrap">
        <table>
          <thead>
            <tr>{headers.map((header) => <th key={header}>{header}</th>)}<th>Action</th></tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.a}-${row.b}`}>
                <td>{row.a}</td><td>{row.b}</td>
                <td><span className={`dashboard-status dashboard-status--${row.tone}`}>{row.status}</span></td>
                <td>{row.date}</td><td><button type="button" className="dashboard-view-button" onClick={onViewAll}>View</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function DashboardTables({ onViewAll }: { onViewAll?: () => void }) {
  return (
    <div className="dashboard-tables">
      <Table title="Recent Issues" rows={issueRows} headers={["Issue", "Repository", "Status", "Last Updated"]} onViewAll={onViewAll} />
      <Table title="Recent AI Work" rows={aiRows} headers={["Repository", "Issue", "Status", "Date"]} onViewAll={onViewAll} />
    </div>
  );
}
