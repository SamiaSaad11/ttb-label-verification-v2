import { useState } from "react";
import { verifyBatch } from "../api";
import ResultPanel from "./ResultPanel";

const TEMPLATE_CSV =
  "filename,beverage_type,brand_name,class_type,alcohol_content,net_contents,country_of_origin,producer_name_address\n" +
  'old_tom.jpg,distilled_spirits,"OLD TOM DISTILLERY","Kentucky Straight Bourbon Whiskey","45% Alc./Vol. (90 Proof)","750 mL","","Old Tom Distillery, Bardstown, KY"\n';

function downloadTemplate() {
  const blob = new Blob([TEMPLATE_CSV], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "label_verification_manifest_template.csv";
  link.click();
  URL.revokeObjectURL(url);
}

function BatchRow({ item }) {
  const [expanded, setExpanded] = useState(false);
  const status = item.result?.overall_status;

  return (
    <>
      <tr className="expandable-row" onClick={() => setExpanded((prev) => !prev)}>
        <td>{expanded ? "▾" : "▸"} {item.filename}</td>
        <td>
          {item.error ? (
            <span className="batch-status-cell fail">error</span>
          ) : (
            <span className={`batch-status-cell ${status}`}>{status.replace("_", " ")}</span>
          )}
        </td>
        <td>{item.result ? `${(item.result.processing_time_ms / 1000).toFixed(1)}s` : "—"}</td>
      </tr>
      {expanded && (
        <tr>
          <td colSpan={3} className="batch-row-details">
            {item.error ? <div className="error-banner">{item.error}</div> : <ResultPanel result={item.result} />}
          </td>
        </tr>
      )}
    </>
  );
}

export default function BatchVerify() {
  const [manifestFile, setManifestFile] = useState(null);
  const [imageFiles, setImageFiles] = useState([]);
  const [batchResult, setBatchResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!manifestFile || imageFiles.length === 0) {
      setError("Please choose a manifest CSV and at least one label image.");
      return;
    }
    setLoading(true);
    setError(null);
    setBatchResult(null);
    try {
      const response = await verifyBatch({ manifestFile, imageFiles });
      setBatchResult(response);
    } catch (err) {
      setError(err.message || "Something went wrong while verifying the batch.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <h2>Batch upload</h2>
        <p className="hint" style={{ marginBottom: 16 }}>
          Upload a manifest CSV (one row per label, matched by filename) alongside all the label images for the batch.{" "}
          <button type="button" className="secondary-link" onClick={downloadTemplate}>
            Download a template CSV
          </button>
        </p>
        <form onSubmit={handleSubmit}>
          <label htmlFor="manifest">Manifest CSV</label>
          <input
            id="manifest"
            type="file"
            accept=".csv"
            required
            onChange={(e) => setManifestFile(e.target.files[0] || null)}
          />

          <label htmlFor="batchImages">Label images</label>
          <input
            id="batchImages"
            type="file"
            accept="image/*"
            multiple
            required
            onChange={(e) => setImageFiles(Array.from(e.target.files || []))}
          />
          <div className="hint">{imageFiles.length} image(s) selected. Filenames must match the manifest.</div>

          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? "Verifying batch…" : "Verify batch"}
          </button>
          {loading && (
            <div className="loading-note">
              Processing {imageFiles.length} label(s) — larger batches take longer.
            </div>
          )}
        </form>

        {error && <div className="error-banner">{error}</div>}
      </div>

      {batchResult && (
        <div className="panel">
          <h2>
            Batch results{" "}
            <span className="processing-time" style={{ marginLeft: 8 }}>
              Total: {(batchResult.total_processing_time_ms / 1000).toFixed(1)}s
            </span>
          </h2>
          <table className="batch-table">
            <thead>
              <tr>
                <th>File</th>
                <th>Status</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {batchResult.items.map((item) => (
                <BatchRow key={item.filename} item={item} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
