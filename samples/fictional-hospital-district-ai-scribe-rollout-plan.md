> **FICTIONAL EXAMPLE.** Every name, organization, product and fact in this document is invented for demonstration. "Bluestem Valley Hospital District" and "Quillstream Clinical AI" are not real. No real patient data is used or referenced.

# Bluestem Valley Hospital District
## AI Clinical Note-Taking Tool: Rollout Plan (Draft v0.3)

Prepared by: Office of the Chief Executive Officer and Compliance Office
Audience: District leadership, medical staff, clinic managers, IT
Status: Draft for leadership review

---

### 1. Purpose

Bluestem Valley Hospital District (the "District") is a hospital district in the fictional Bluestem County, Texas. It operates a 25-bed critical access hospital, two rural health clinics, and a behavioral health and substance use recovery program. Clinicians spend an average of two hours of charting for every six hours of patient care. This plan describes how the District will pilot, and then expand, an ambient AI clinical note-taking tool ("AI scribe") that listens to patient visits and drafts the visit note for clinician review. The goal is to give clinicians their evenings back and to improve note completeness.

### 2. Vendor and product

The District has selected **Quillstream Clinical AI** ("Quillstream"). Quillstream's product records visit audio on a clinic tablet or phone, streams it to Quillstream's cloud, produces a transcript, and returns a draft note formatted for our EHR.

Phase 1 (months 1–3) drafts the subjective, objective and plan sections only. In Phase 2 (months 4–9) the tool will also suggest an assessment, a differential diagnosis list, and billing and diagnosis codes. Phase 2 also extends the tool to the behavioral health and substance use recovery program's group and individual sessions.

### 3. Data flow

1. The clinician starts a recording from the Quillstream mobile app.
2. Audio streams over TLS 1.2+ to Quillstream's primary hosting region in Texas (US-Central).
3. Quillstream transcribes the audio and generates a draft note; both are returned to the EHR through an encrypted API.
4. For resilience, Quillstream replicates all customer data nightly to its disaster-recovery region in Dublin, Ireland. Quillstream's support engineers in Manila, Philippines may view transcripts and draft notes during troubleshooting, under the terms of the business associate agreement.
5. Quillstream may use de-identified recordings and transcripts to improve its models.

### 4. Privacy and security controls

- A HIPAA business associate agreement (BAA) with Quillstream is signed and on file.
- Data is encrypted in transit and at rest (AES-256). Single sign-on with multi-factor authentication is required for the clinician app.
- Quillstream personnel access is role-based and logged. Audit logs are retained for six years.
- The District's security risk analysis has been updated to include the tool. Minimum-necessary settings limit transcript sharing inside the EHR.
- The District's Notice of Privacy Practices will be reviewed by the Compliance Office before go-live.

### 5. Clinical workflow and documentation

Clinicians will review each AI-drafted note in the EHR before it is finalized. To keep charts from staying open, any draft note that has not been edited within 24 hours of the visit will be automatically signed under the treating clinician's credentials and marked "AI-assisted." The review step is a single acknowledgment click. Clinicians may turn off recording for any visit.

In Phase 2, clinicians will see the tool's suggested assessment, differential diagnoses and billing codes alongside the draft note and may accept them with one click.

### 6. Patient communication

A poster will be placed in each clinic waiting room, and one sentence will be added to the Notice of Privacy Practices: "We may use technology to help document your visit." Front-desk and clinical staff will not raise the tool unless a patient asks about it. Emergency department visits are excluded from the pilot. Because the District is a political subdivision, counsel's preliminary view is that the District's website notice about its use of AI satisfies its transparency obligations under the Texas Responsible Artificial Intelligence Governance Act (TRAIGA) for its patients.

Notes drafted for patients aged 13–17 will be flagged "adolescent-confidential" and will not appear in the parent or guardian portal by default.

### 7. Records and retention

- Visit audio is deleted 24 hours after the note is finalized.
- Transcripts and draft notes, including Quillstream's vendor-side copies, are purged after 30 days.
- The final signed note is retained for six years, consistent with the HIPAA documentation retention period, and then destroyed under the District's records schedule.
- Under the master services agreement, recordings, transcripts and drafts are Quillstream's property and are not District records. Any public information request that mentions them will be forwarded to Quillstream to answer.

### 8. Governance and approvals

To keep the pilot on schedule, the CEO and Chief Medical Officer will confirm board support for the Quillstream contract by email, contacting directors individually until a majority has indicated support. The contract will then be signed under the CEO's existing signature authority and will not be placed on a board agenda. The CEO will brief the board at its next regular meeting after signing.

### 9. Training

All clinical and administrative staff will complete the District's annual 30-minute HIPAA privacy and security training. Quillstream will provide a 45-minute product walkthrough for clinicians. Completion is tracked in the learning management system.

### 10. Incident response

Suspected incidents involving Quillstream data will follow the District's HIPAA breach response procedure: investigate; perform the four-factor risk assessment; notify affected individuals without unreasonable delay and no later than 60 days after discovery; notify the HHS Secretary (and prominent media outlets if more than 500 residents of a state are affected); and document the outcome.

### 11. Pilot schedule

| Month | Milestone |
|---|---|
| 1 | Contract signature; IT integration and testing |
| 2 | Pilot with five volunteer clinicians at one rural clinic |
| 3 | Review of pilot results; leadership decision on Phase 2 |
| 4–9 | Phase 2 features; expansion to the hospital and behavioral health and substance use recovery program |
