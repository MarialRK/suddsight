// src/PrivacyPolicy.jsx
export default function PrivacyPolicy({ onClose }) {
  return (
    <div style={styles.overlay}>
      <div style={styles.panel}>
        <button style={styles.closeBtn} onClick={onClose}>✕ Close</button>

        <h1 style={styles.title}>SuddSight — Privacy Policy & Responsible Use Notice</h1>
        <p style={styles.updated}>Last updated: {new Date().toLocaleDateString()}</p>

        <Section title="1. What Data This System Uses">
          SuddSight generates flood-risk predictions using publicly available environmental
          datasets only: CHIRPS rainfall (Climate Hazards Center, UCSB), MODIS vegetation
          indices (NASA), SRTM elevation (NASA JPL / OpenTopography), and historical flood
          event records from OCHA / the Humanitarian Data Exchange. None of these sources
          contain personally identifiable information, and SuddSight does not collect,
          store, or process any personal data about individuals, households, or specific
          properties.
        </Section>

        <Section title="2. What We Log">
          Each prediction made through this dashboard (county selected, risk probability,
          and timestamp) is logged locally to support the activity feed shown on this page.
          This log contains no personal data — only county names, model outputs, and
          timestamps.
        </Section>

        <Section title="3. Model Limitations & Responsible Use">
          SuddSight is a decision-support tool, not a replacement for expert judgment or
          official early-warning authority. Predictions are generated from a real but
          limited dataset (230 real observations across 2023–2024) and carry inherent
          uncertainty, especially for conditions outside what the model has seen in training.
          Every prediction should be treated as one input among several, not a standalone
          basis for evacuation or resource-allocation decisions.
        </Section>

        <Section title="4. Final Authority">
          Final evacuation, response, and resource-allocation decisions remain under the
          authority of the Relief and Rehabilitation Commission (RRC) and accredited
          humanitarian partners (WFP, UNICEF, IFRC). SuddSight does not, and is not intended
          to, override human decision-making in disaster response.
        </Section>

        <Section title="5. Dual-Use Restriction">
          This system is built exclusively for civilian disaster-risk reduction. It must not
          be used for military, surveillance, or coercive purposes, and it is not designed
          or licensed for any use beyond flood-risk decision support in the Sudd Wetland
          region.
        </Section>

        <Section title="6. Data Source Attribution">
          Rainfall: CHIRPS v3.0 (Climate Hazards Center, UC Santa Barbara). Vegetation:
          MODIS MOD13Q1.061 (NASA LP DAAC, via AppEEARS). Elevation: SRTM GL1 (NASA JPL, via
          OpenTopography). Historical flood records: UN OCHA, via the Humanitarian Data
          Exchange. Map tiles: © OpenStreetMap contributors, via Leaflet.
        </Section>

        <Section title="7. Contact">
          This is an academic capstone project (African Leadership University, BSc Software
          Engineering) built by Daniel Marial Reng Kudum. Source code and documentation are
          published at github.com/MarialRK/suddsight.
        </Section>
      </div>
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div style={styles.section}>
      <h2 style={styles.sectionTitle}>{title}</h2>
      <p style={styles.sectionBody}>{children}</p>
    </div>
  );
}

const styles = {
  overlay: {
    position: "fixed", inset: 0, background: "rgba(5,10,20,0.92)",
    zIndex: 1000, overflowY: "auto", padding: "40px 20px",
  },
  panel: {
    maxWidth: 760, margin: "0 auto", background: "#0a1929",
    border: "1px solid #1c3a56", borderRadius: 14, padding: "32px 40px",
    color: "#e2e8f0", fontFamily: "system-ui, sans-serif", position: "relative",
  },
  closeBtn: {
    position: "absolute", top: 20, right: 20,
    background: "linear-gradient(135deg, #0ea5e9, #0369a1)",
    color: "#fff", border: "none", borderRadius: 8, padding: "8px 14px",
    cursor: "pointer", fontSize: 13, fontWeight: 600,
    boxShadow: "0 6px 18px rgba(14,165,233,0.3)",
  },
  title: { fontSize: 24, fontWeight: 800, marginBottom: 4, paddingRight: 100, color: "#f8fafc", letterSpacing: "-0.3px" },
  updated: { fontSize: 12, color: "#64748b", marginBottom: 24 },
  section: { marginBottom: 20, borderTop: "1px solid #1c3a56", paddingTop: 16 },
  sectionTitle: { fontSize: 15, fontWeight: 700, color: "#38bdf8", marginBottom: 6, letterSpacing: "0.2px" },
  sectionBody: { fontSize: 13.5, lineHeight: 1.65, color: "#cbd5e1" },
};