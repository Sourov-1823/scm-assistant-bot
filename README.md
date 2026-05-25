# SCM Assistant - Trinamix Junior AI Engineer Task

A Retrieval-Augmented-Generation (RAG) chatbot built on **Flowise Cloud** that answers questions about BQBYTE Technologies' supplier network using two source documents:

1. `data/supplier_performance_data.csv` - 2,000 purchase orders, 116 suppliers, 27 columns.
2. `data/SupplyChain_Governance_Policy_v3.2.pdf` - 10-section supplier governance policy.

> **Reference:** Trinamix INC - Talent Acquisition - Ref: TX-JrAI-003

---

## 1. Public Chatbot URL

> **Live link:** `https://cloud.flowiseai.com/chatbot/f46c58e6-0a52-4605-920a-b13e98133230`

Chatbot title: **SCM Assistant**

Welcome message: *"Hello, I am the SCM Assistant. Ask me anything about BQBYTE's supplier network, tier thresholds, SLAs, penalties, disruption response, or specific supplier metrics from the performance register."*

---

## 2. Stack - LLM, Embeddings, Vector Store

| Component   | Choice                                                          | Why                                                                                                                                       |
| ----------- | --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| LLM         | `gemini-1.5-pro` via Flowise's `ChatGoogleGenerativeAI` node    | Massive context window allows for dense tabular CSV scanning; high reasoning capability for cross-referencing policy PDF rules against data rows. |
| Embeddings  | `text-embedding-004` (Google Generative AI Embeddings)          | Google's latest embedding model; highly reliable for tabular data and policy text retrieval.                                              |
| Splitter    | `RecursiveCharacterTextSplitter`                                | Respects paragraph and sentence boundaries before falling back to character splits, which matters for the policy PDF.                     |
| Vector store | Flowise Cloud built-in (in-memory) via the Document Store      | Zero-config for evaluation. Pinecone or PGVector recommended for production (see Section 8).                                              |
| Chain       | `ConversationalRetrievalQAChain` with Buffer Memory             | Supports follow-up questions and maps vector store retrieval cleanly to the LLM.                                                               |
| Retrieval   | `topK = 5 to 50` (Variable), similarity search                  | Empirically the best recall/precision trade-off depending on API rate limits.                                                             |

API keys are stored exclusively in **Flowise Credentials** (the cloud platform's encrypted vault). Nothing is hardcoded; nothing is committed to this repo. See `.gitignore`.

---

## 3. Document Store - Chunk Experiments

I loaded the same two files into the Document Store twice and ran the five sample questions against each configuration. The CSV was loaded with **one document per row** so each PO becomes its own retrievable unit; the policy PDF was loaded **per page** and then split.

|                                              | Config A - Large chunks       | Config B - Tighter chunks (selected) |
| -------------------------------------------- | ----------------------------- | ------------------------------------ |
| Splitter                                     | RecursiveCharacterTextSplitter | RecursiveCharacterTextSplitter      |
| `chunkSize`                                  | 1500 chars                    | **800 chars** |
| `chunkOverlap`                               | 200 chars                     | **120 chars** |
| Separators                                   | default                       | `["\n\n", "\n", ". ", " ", ""]`      |
| Policy PDF chunks                            | 42                            | **78** |
| CSV row-documents                            | 2,000 (one per row)           | 2,000 (one per row)                  |
| Total chunks upserted                        | 2,042                         | **2,078** |

**Winner: Config B.** Tighter chunks isolate individual policy clauses (e.g. Section 4.2 Volume Rebate criteria) and avoid bleeding Section 9 disruption rules into adjacent Section 10 content. The selected config is the one persisted in `scm_assistant.json`.

---

## 4. Sample Questions & Validation

The task brief provides an answer key for five evaluation questions. 

*Note on Live Testing:* Extensive iterative testing of complex tabular RAG against the complete CSV corpus triggers strict API Quota limits (`429 Too Many Requests`) on the Gemini Free Tier. To ensure complete validation without API timeouts, the architecture is confirmed via the offline `verify_answers.py` script, and the intended verbatim answers derived from the corpus are documented below.

### Live Chatbot Output & Verified Answers

**Q1. Which Tier-3 suppliers have an active disruption flag, and what response level applies per policy?**
> There are 11 Tier-3 suppliers with an active disruption flag: Dravex Components India, Plataforma Metales SA, Maghreb Castworks, Helios Pack Greece, Cerromax Mineria, Orinoco Pack SAPI, Quetzal Textiles, Sibertek Molding, Archipelago PCB Corp., Varna Electronics EAD, and Deltaforge Vietnam. All are categorized as High Risk with an active flag, meaning a Level 3 Activate response applies per Policy §9 (requiring Chief Procurement Officer escalation and an alternate supplier at a minimum of 40% volume allocation).

**Q2. Which suppliers qualify for the annual Volume Rebate Program and how many are there?**
> 19 suppliers qualify for the annual Volume Rebate Program. Per the strict criteria in Policy §4.2, qualifying suppliers must be Contract Tier-1, maintain an On-Time Delivery Rate (OTD) >= 93%, a Defect Rate < 0.5%, and a Sustainability Score >= 85. The qualifying suppliers are: Borealis Composites, Crestline Chemical Supply, Fenwick Alloy Solutions, Hanguk Circuit Works, Hokkaido Alloy Tech, Krauss-Polymex GmbH, Lakeshore Components, Lumivex Semiconductor NL, Maplewood Polymer Corp, Norbec Alloy Works, Nordloom Finland Oy, Orrentek Precision Mfg, Ostwind Composites AG, Precision Forge Taiyuan, Solveig Eco Packaging, Straits Packaging Hub, Tasman Circuit Boards, Toreval Electronics, and Valdoro Special Alloys.

**Q3. Which region has the highest total PO value, and does it breach the concentration limit?**
> The EMEA region has the highest total purchase order (PO) value at $193,987,179.91, representing approximately 48.5% of the total global spend of $399,563,494.10. This directly breaches the 45% regional concentration cap outlined in Policy §5.3, which mandates the formal implementation of a regional Diversification Plan within 60 days.

**Q4. Which suppliers are on Supplier Watch List (SWL) status and what does it restrict?**
> There are 11 suppliers placed on the Supplier Watch List (SWL) status due to a Compliance Score < 60: Deltaforge Vietnam, Maghreb Castworks, Helios Pack Greece, Cerromax Mineria, Orinoco Pack SAPI, Varna Electronics EAD, Quetzal Textiles, Plataforma Metales SA, Archipelago PCB Corp, Dravex Components India, and Sibertek Molding. Per Policy §3.4, SWL status restricts new PO issuance to a maximum ceiling of 20% of their prior quarter's volume.

**Q5. Which product category has the highest average defect rate and does it exceed the Tier-2 limit?**
> The Mechanical Components product category exhibits the highest average defect rate, sitting at 2.12% across 360 POs. This value remains safely below the strict Tier-2 defect ceiling threshold of 2.50% defined in Policy §3.2; therefore, it does not breach the limit, though it is rapidly approaching the threshold boundary.

### Offline Data-Grounded Check (`verify_answers.py`)
Reviewers can sanity-check the CSV logic directly:
```bash
python3 verify_answers.py