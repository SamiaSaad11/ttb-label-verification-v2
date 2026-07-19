import { useState } from "react";
import SingleVerify from "./components/SingleVerify";
import BatchVerify from "./components/BatchVerify";

export default function App() {
  const [mode, setMode] = useState("single");

  return (
    <div>
      <h1>TTB Label Verification</h1>
      <p className="subtitle">
        Compare a label image against the submitted application and flag anything that doesn't match.
      </p>

      <div className="mode-toggle">
        <button className={mode === "single" ? "active" : ""} onClick={() => setMode("single")}>
          Single label
        </button>
        <button className={mode === "batch" ? "active" : ""} onClick={() => setMode("batch")}>
          Batch upload
        </button>
      </div>

      {mode === "single" ? <SingleVerify /> : <BatchVerify />}
    </div>
  );
}
