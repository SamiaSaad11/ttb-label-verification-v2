import { useState } from "react";
import { verifyLabel } from "../api";
import ResultPanel from "./ResultPanel";

const EMPTY_FORM = {
  beverageType: "distilled_spirits",
  brandName: "",
  classType: "",
  alcoholContent: "",
  netContents: "",
  countryOfOrigin: "",
  producerNameAddress: "",
};

export default function SingleVerify() {
  const [form, setForm] = useState(EMPTY_FORM);
  const [imageFile, setImageFile] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  function updateField(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!imageFile) {
      setError("Please choose a label image first.");
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await verifyLabel({
        imageFile,
        beverageType: form.beverageType,
        brandName: form.brandName,
        classType: form.classType,
        alcoholContent: form.alcoholContent,
        netContents: form.netContents,
        countryOfOrigin: form.countryOfOrigin,
        producerNameAddress: form.producerNameAddress,
      });
      setResult(response);
    } catch (err) {
      setError(err.message || "Something went wrong while verifying the label.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <h2>Application details</h2>
        <form onSubmit={handleSubmit}>
          <label htmlFor="beverageType">Beverage type</label>
          <select
            id="beverageType"
            value={form.beverageType}
            onChange={(e) => updateField("beverageType", e.target.value)}
          >
            <option value="distilled_spirits">Distilled spirits</option>
            <option value="wine">Wine</option>
            <option value="beer">Beer / malt beverage</option>
          </select>

          <label htmlFor="brandName">Brand name (as submitted on application)</label>
          <input
            id="brandName"
            type="text"
            required
            value={form.brandName}
            onChange={(e) => updateField("brandName", e.target.value)}
            placeholder='e.g. "OLD TOM DISTILLERY"'
          />

          <label htmlFor="classType">Class / type designation</label>
          <input
            id="classType"
            type="text"
            required
            value={form.classType}
            onChange={(e) => updateField("classType", e.target.value)}
            placeholder='e.g. "Kentucky Straight Bourbon Whiskey"'
          />

          <label htmlFor="alcoholContent">Alcohol content</label>
          <input
            id="alcoholContent"
            type="text"
            required
            value={form.alcoholContent}
            onChange={(e) => updateField("alcoholContent", e.target.value)}
            placeholder='e.g. "45% Alc./Vol. (90 Proof)"'
          />

          <label htmlFor="netContents">Net contents</label>
          <input
            id="netContents"
            type="text"
            required
            value={form.netContents}
            onChange={(e) => updateField("netContents", e.target.value)}
            placeholder='e.g. "750 mL"'
          />

          <label htmlFor="countryOfOrigin">Country of origin (optional, imports only)</label>
          <input
            id="countryOfOrigin"
            type="text"
            value={form.countryOfOrigin}
            onChange={(e) => updateField("countryOfOrigin", e.target.value)}
            placeholder='e.g. "Product of Scotland"'
          />

          <label htmlFor="producerNameAddress">Producer name/address (optional)</label>
          <input
            id="producerNameAddress"
            type="text"
            value={form.producerNameAddress}
            onChange={(e) => updateField("producerNameAddress", e.target.value)}
            placeholder='e.g. "Old Tom Distillery, Bardstown, KY"'
          />

          <label htmlFor="labelImage">Label image</label>
          <input
            id="labelImage"
            type="file"
            accept="image/*"
            required
            onChange={(e) => setImageFile(e.target.files[0] || null)}
          />
          <div className="hint">JPEG, PNG, or WebP. A clear, well-lit photo works best.</div>

          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? "Verifying…" : "Verify label"}
          </button>
          {loading && <div className="loading-note">Reading the label — this usually takes a few seconds.</div>}
        </form>

        {error && <div className="error-banner">{error}</div>}
      </div>

      {result && (
        <div className="panel">
          <h2>Results</h2>
          <ResultPanel result={result} />
        </div>
      )}
    </div>
  );
}
