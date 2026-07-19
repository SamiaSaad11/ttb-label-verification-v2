const OVERALL_TEXT = {
  pass: "Passes automated checks",
  needs_review: "Needs human review",
  fail: "Failed automated checks",
};

const OVERALL_ICON = {
  pass: "✓",
  needs_review: "⚠",
  fail: "✕",
};

function FieldCard({ field }) {
  const isLongText = field.field === "government_warning";

  return (
    <div className={`field-card ${field.status}`}>
      <div className="field-card-header">
        <span>{field.label}</span>
        <span className={`field-status-tag ${field.status}`}>{field.status}</span>
      </div>

      {isLongText ? (
        <div className="field-values" style={{ gridTemplateColumns: "1fr" }}>
          <div>
            <div className="value-label">Required text</div>
            <div>{field.submitted_value}</div>
          </div>
          <div>
            <div className="value-label">Read from label</div>
            <div>{field.extracted_value || "(not found)"}</div>
          </div>
        </div>
      ) : (
        <div className="field-values">
          <div>
            <div className="value-label">Application</div>
            <div>{field.submitted_value || "—"}</div>
          </div>
          <div>
            <div className="value-label">Label</div>
            <div>{field.extracted_value || "(not found)"}</div>
          </div>
        </div>
      )}

      <div className="field-detail">{field.detail}</div>
    </div>
  );
}

export default function ResultPanel({ result }) {
  return (
    <div>
      <div className={`overall-banner ${result.overall_status}`}>
        <span>{OVERALL_ICON[result.overall_status]}</span>
        <span>{OVERALL_TEXT[result.overall_status]}</span>
        <span className="processing-time">Verified in {(result.processing_time_ms / 1000).toFixed(1)}s</span>
      </div>
      {result.fields.map((field) => (
        <FieldCard key={field.field} field={field} />
      ))}
    </div>
  );
}
