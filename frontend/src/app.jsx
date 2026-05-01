import React, { useState } from "react";
import API from "./api";
import {
  UploadCloud,
  FileText,
  Trophy,
  Download,
  Search,
  Loader2,
} from "lucide-react";

function App() {
  const [files, setFiles] = useState([]);
  const [results, setResults] = useState([]);
  const [top10, setTop10] = useState([]);
  const [remaining, setRemaining] = useState([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files));
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      alert("Please upload at least one resume");
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("resumes", file));

    setLoading(true);

    try {
      const res = await API.post("/api/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setResults(res.data.all);
      setTop10(res.data.top10);
      setRemaining(res.data.remaining);
    } catch (err) {
      alert("Upload failed. Check backend.");
    } finally {
      setLoading(false);
    }
  };

  const filterData = (data) =>
    data.filter((item) =>
      `${item.name} ${item.registerNumber} ${item.fileName}`
        .toLowerCase()
        .includes(search.toLowerCase())
    );

  const downloadReport = () => {
    window.open("http://localhost:5000/api/download-report", "_blank");
  };

  return (
    <div className="page">
      <header className="hero">
        <div className="hero-left">
          <p className="eyebrow">Bulk Resume Ranking System</p>
          <h1>PlaceRank AI</h1>
          <p className="subtitle">
            Upload 100+ resumes and rank candidates using SRM placement
            evaluation metrics.
          </p>
        </div>

        <div className="hero-card">
          <Trophy size={34} />
          <h3>Top 10 Highlighting</h3>
          <p>
            The highest scoring resumes are shown first, followed by the
            remaining candidates.
          </p>
        </div>
      </header>

      <section className="upload-box">
        <div className="upload-inner">
          <div className="upload-icon">
            <UploadCloud size={42} />
          </div>

          <h2>Upload Resumes</h2>
          <p className="upload-subtitle">Accepted formats: PDF, DOCX, TXT</p>

          <div className="file-instruction">
            <p>Name each resume file in this format</p>
            <strong>YOUR NAME - YOUR REGISTER NUMBER</strong>
            <span>Example: Manasa Praveen - RA2411028010049.pdf</span>
          </div>

          <div className="upload-actions">
            <label className="file-label">
              Choose Resumes
              <input
                type="file"
                multiple
                accept=".pdf,.docx,.txt"
                onChange={handleFileChange}
              />
            </label>

            <button
              className="primary-btn"
              onClick={handleUpload}
              disabled={loading}
            >
              {loading ? (
                <>
                  <Loader2 className="spin" size={18} />
                  Processing...
                </>
              ) : (
                "Analyze & Rank Resumes"
              )}
            </button>
          </div>

          {files.length > 0 && (
            <div className="file-count">
              <FileText size={18} />
              {files.length} file(s) selected
            </div>
          )}
        </div>
      </section>

      {results.length > 0 && (
        <>
          <section className="toolbar">
            <div className="search-box">
              <Search size={18} />
              <input
                type="text"
                placeholder="Search by name, register number or file..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <button className="download-btn" onClick={downloadReport}>
              <Download size={18} />
              Download Excel Report
            </button>
          </section>

          <section className="stats">
            <div>
              <h3>{results.length}</h3>
              <p>Total Resumes</p>
            </div>
            <div>
              <h3>{top10.length}</h3>
              <p>Top Ranked</p>
            </div>
            <div>
              <h3>{results[0]?.score}</h3>
              <p>Highest Score</p>
            </div>
          </section>

          <ResumeTable
            title="Top 10 Ranked Resumes"
            data={filterData(top10)}
            highlighted={true}
          />

          <ResumeTable
            title="Remaining Resumes"
            data={filterData(remaining)}
            highlighted={false}
          />
        </>
      )}

      <div className="watermark">
        Made by Manasa Praveen (RA2411028010049)
      </div>
    </div>
  );
}

function ResumeTable({ title, data, highlighted }) {
  return (
    <section className={highlighted ? "table-section top-section" : "table-section"}>
      <div className="section-title">
        <h2>{title}</h2>
        {highlighted && <span>Top scoring candidates</span>}
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Name</th>
              <th>Register No.</th>
              <th>Resume File</th>
              <th>Score / 100</th>
              <th>Strong Areas</th>
              <th>Missing Areas</th>
              <th>Suggestions</th>
            </tr>
          </thead>

          <tbody>
            {data.length === 0 ? (
              <tr>
                <td colSpan="8" className="empty">
                  No resumes found.
                </td>
              </tr>
            ) : (
              data.map((item) => (
                <tr key={`${item.rank}-${item.fileName}`}>
                  <td className="rank">{item.rank}</td>
                  <td className="name">{item.name}</td>
                  <td>{item.registerNumber}</td>
                  <td>{item.fileName}</td>
                  <td>
                    <span className="score">{item.score}</span>
                  </td>
                  <td>
                    {item.strongAreas.length > 0
                      ? item.strongAreas.join(", ")
                      : "Not clearly found"}
                  </td>
                  <td>
                    {item.missingAreas.length > 0
                      ? item.missingAreas.join(", ")
                      : "None"}
                  </td>
                  <td>
                    {item.suggestions.length > 0
                      ? item.suggestions.join(", ")
                      : "Profile looks strong"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default App;