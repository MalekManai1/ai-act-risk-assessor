# Cahier des charges — AI Act Compliance Analyzer (v2)

### Accélérateur d'évaluation de conformité des systèmes d'IA au Règlement (UE) 2024/1689 — RAG + graphe de connaissances + pipeline de décision traçable

| | |
|---|---|
| **Stagiaire** | Malek Manai — Cycle ingénieur, spécialité IA (ESPRIT) |
| **Entreprise** | EY Tunisie — Consulting, AI & Data (Responsible AI) |
| **Durée** | 5 à 6 semaines (S6 non garantie) |
| **Type** | Application web + RAG + graphe + génération de rapport |
| **Livrable** | Prototype déployable de pré-évaluation AI Act, traçable et **évalué** |
| **Version** | v2 — intègre : fidélité de citation, évaluation honnête, disclaimer + validation humaine, calendrier réglementaire daté, repli UI/Streamlit, périmètre KB resserré, **MCP Hugging Face (SHOULD) + roadmap MCP** |

---

## 1. Contexte & problématique (résumé)

Le Règlement (UE) 2024/1689 (EU AI Act) classe les systèmes d'IA en quatre niveaux de risque (interdit, haut risque, limité, minimal) avec obligations différenciées et sanctions jusqu'à 35 M€ / 7 % du CA mondial. EY commercialise déjà une prestation **Responsible AI Readiness Assessment**, aujourd'hui réalisée **manuellement** (lecture du texte, classification, mappage des obligations, analyse d'écarts, rapport) — chronophage et inégale selon le consultant.

> **Problématique :** comment réduire cette évaluation de plusieurs heures à moins d'une minute, avec une classification **fiable, traçable, citée à la source et mesurée**, l'humain restant décideur ?

**Note réglementaire (à dater dans le rapport — correctif council).** Au moment de la rédaction (T2 2026), le report des obligations « haut risque » de l'Annexe III au **2 décembre 2027** résulte d'un **accord politique provisoire** (Digital Omnibus) **non encore formellement adopté** ; jusqu'à publication au Journal officiel, l'échéance du **2 août 2026** reste juridiquement active. La base de connaissances est donc **versionnée** et les échéances **paramétrables**. Cette incertitude renforce la demande de diagnostics à jour.

---

## 2. Architecture (cœur technique)

Le système est un **pipeline de décision orchestré** (LangGraph) sur la base de connaissances AI Act. Il combine **deux mécanismes complémentaires** :

- **RAG (sémantique)** — pour *classer* : recherche des passages pertinents du texte de l'AI Act et génération d'une réponse **citée** (article + chapitre).
- **Graphe de connaissances (déterministe)** — pour *mapper les obligations* : traversée `Niveau de risque → Domaine (Annexe III) → Article → Obligation`. Lookups déterministes, donc **reproductibles et auditables** (là où le RAG est probabiliste).

Ce découpage est volontaire : la classification exige du raisonnement sur texte (RAG), le mappage des obligations exige de la **rigueur déterministe** (graphe).

```
        Description / model card / PDF du système d'IA
                          │
                          ▼
                 [S1] Profiling  ── extrait finalité, domaine, users, données, autonomie
                          │
                          ▼
        [S2] Risk Classification (RAG)  ── Art. 5 ? → Annexe III/Art. 6 ? → Art. 50 ? → minimal
                          │ (tier + articles cités + confiance indicative)
        ┌─────────────────┼──────────────────────────────────────────────┐
        │  branche A : pratique interdite (Art. 5) détectée               │
        │             → court-circuit, escalade humaine immédiate         │
        │  branche B : confiance faible OU cas borderline                 │
        │             → revue humaine obligatoire avant suite             │
        └─────────────────┼──────────────────────────────────────────────┘
                          ▼
        [S3] Obligations & Gaps (Graphe + RAG)
                          │   obligations via traversée du graphe
                          │   écarts via comparaison à la doc fournie
                          │ (branche C : preuve insuffisante → "information manquante", pas d'invention)
                          ▼
        [H] ✋ Porte de validation humaine  ── le consultant valide / corrige tier, articles, écarts
                          │
                          ▼
        [S4] Report Generation  ── rapport daté + disclaimer + table des preuves (PDF)
```

**Justification de l'orchestration (correctif council).** Le pipeline n'est pas purement linéaire : trois branchements conditionnels (A : court-circuit Art. 5 ; B : escalade si confiance faible/borderline ; C : « information manquante ») **plus une porte de validation humaine** justifient l'emploi de LangGraph (état, routing, `interrupt()`) plutôt qu'un simple enchaînement de fonctions.

**MCP — intégration et roadmap.**
- **SHOULD (S5)** : le **serveur MCP Hugging Face** (officiel) est intégré via `langchain-mcp-adapters` pour récupérer dynamiquement des model cards. Cela ajoute un comportement visiblement agentique (l'outil va chercher la donnée externe lui-même) sans alourdir le MVP : en repli, les model cards sont simplement pré-téléchargées.
- **Roadmap (post-stage)** : **exposer le RAG AI Act comme un serveur MCP propre** (`classify_ai_system`, `get_obligations`, `check_gaps`). N'importe quel agent MCP-compatible de l'écosystème EY pourrait alors interroger la base AI Act comme un outil standardisé. C'est la transformation de l'accélérateur en **composant réutilisable interopérable** — le vrai bénéfice stratégique de MCP pour EY, à terme.

---

## 3. Documents & données

### 3.1 Base de connaissances AI Act (resserrée — correctif council)

- **Source** : Règlement (UE) 2024/1689, texte du Journal officiel via **EUR-Lex** (librement réutilisable).
- **Périmètre indexé (articles porteurs uniquement, pour tenir en S1)** : **Art. 5** (interdits), **Art. 6 + Annexe III** (haut risque), **Art. 50** (risque limité / transparence), **Chapitre V** (GPAI), **Art. 9–15** (obligations haut risque). Le reste du texte est hors périmètre MVP.
- **Structuration** : un document par article/annexe, indexé dans la base vectorielle, métadonnées `{chapitre, article, niveau_concerné, type_obligation}`.
- **Graphe** : ~150 nœuds `Niveau → Domaine → Article → Obligation`, stocké en JSON/SQLite, parcouru par lookups.

### 3.2 Données de test (2 sources principales — correctif council)

| Source | Couverture | Format | Statut |
|---|---|---|---|
| **Algorithmeregister néerlandais** (algoritmes.overheid.nl) | Systèmes publics réels, souvent **haut risque** | CSV / Excel | **MVP** |
| **Model cards Hugging Face** (`huggingface_hub`) | **GPAI / limité / minimal** + complétude documentaire | Markdown / API | **MVP** (pré-téléchargées) · **SHOULD** : récupération dynamique via MCP (FR-10) |
| UK ATRS, registres Amsterdam/Helsinki | Cas publics additionnels | CSV/JSON/PDF | Extension |
| System cards (Claude, GPT, Gemini) | GPAI à risque systémique (Chap. V) | Documents | Extension |
| AI Incident Database | Cas interdits / sensibles (tests négatifs) | API | Extension |

Les deux sources MVP couvrent à elles seules **haut risque** (registre NL) et **GPAI/limité/minimal** (model cards) — suffisant pour démontrer les quatre niveaux.

### 3.3 Gold set d'évaluation (~25–30 cas)

Répartition : ~10 haut risque, ~5 limité, ~5 minimal, ~3 interdits, ~3 GPAI. **Vérité-terrain établie à partir du texte de l'Act, et validée par l'encadrant pour les cas ambigus** (la classification AI Act est en partie interprétative — voir §6). Chaque cas porte une **phrase d'usage explicite** + page(s)/article(s) attendu(s) pour mesurer le retrieval et la fidélité de citation.

---

## 4. Tech stack

| Couche | Choix | Rôle |
|---|---|---|
| Orchestration | **LangGraph** | Pipeline + branchements conditionnels + `interrupt()` (porte humaine) |
| Backend | **FastAPI** (Python, Pydantic) | API REST, sorties structurées par étape |
| RAG | **Chroma / FAISS** (ou pgvector) + embeddings | Recherche sémantique sur le texte de l'AI Act |
| Graphe | **JSON / SQLite** (option Neo4j-lite) | Mappage déterministe des obligations |
| LLM | **API Claude**, sorties JSON structurées | Profilage, classification, rédaction |
| Parsing | **PyMuPDF** (PDF), Markdown (model cards) | Ingestion documentaire |
| Rapport | **ReportLab** (ou HTML → PDF) | Rapport daté avec table des preuves |
| **UI** | **Streamlit (MUST)** · React/Vite (SHOULD) | Saisie/upload → résultat → export PDF |
| Déploiement | **Docker** | Render / Railway / VM / HF Spaces |
| Observabilité | Journalisation structurée | Trace par étape (entrées, citations, branchements, validations) |
| MCP (SHOULD) | **Hugging Face MCP Server** via `langchain-mcp-adapters` | Récupération dynamique de model cards à la volée (§5 FR-10) |

> **Repli UI (correctif council)** : React n'est plus « must ». L'UI MVP est **Streamlit** (ou API/CLI + export) ; React est un bonus (SHOULD) qui sécurise la démo sans bloquer la livraison.

---

## 5. Exigences fonctionnelles (FR)

- **FR-1 — Saisie système** : saisir une description / coller une model card / uploader un PDF.
- **FR-2 — Profilage** : extraire finalité, domaine, utilisateurs, données, autonomie (sortie structurée).
- **FR-3 — Classification du risque (RAG)** : déterminer le niveau (interdit / haut / limité / minimal) avec **articles cités** et score de confiance **indicatif** (non probabiliste).
- **FR-4 — Branchements** : court-circuit si Art. 5 ; escalade humaine si confiance faible/borderline ; « information manquante » si preuve insuffisante (pas d'invention).
- **FR-5 — Mappage des obligations** : récupérer les obligations applicables par traversée du graphe (ex. Art. 9–15 pour le haut risque).
- **FR-6 — Analyse d'écarts** : comparer la documentation fournie aux obligations → liste d'écarts (statut, sévérité, preuve).
- **FR-7 — Validation humaine** : porte obligatoire où le consultant valide/corrige tier, articles, obligations et écarts ; corrections journalisées.
- **FR-8 — Rapport** : générer un PDF daté (synthèse, classification citée, obligations, écarts priorisés, remédiation, échéances, **disclaimer**, table des preuves).
- **FR-9 — Évaluation** : exécuter le harnais sur le gold set et produire les métriques (§6).
- **FR-10 — Récupération dynamique de model cards (SHOULD)** : l'utilisateur saisit un identifiant de modèle Hugging Face → le pipeline récupère automatiquement la model card via le **serveur MCP Hugging Face** (`langchain-mcp-adapters`) et l'injecte à l'étape de profilage. Valeur : comportement visiblement agentique (l'outil va chercher la donnée lui-même) + démonstration de l'interopérabilité MCP. *Si non implémenté, les model cards sont pré-téléchargées (fonctionnement MVP inchangé).*

## 6. Exigences non fonctionnelles (NFR)

- **NFR-1 — Traçabilité** : chaque conclusion de classification renvoie à l'article/chapitre source (citation document + référence).
- **NFR-2 — Fidélité de citation** *(correctif council, central)* : l'article cité doit **réellement justifier** la classification. Mesurée par échantillonnage manuel + jugement LLM-as-judge en appoint (cf. métriques).
- **NFR-3 — Anti-hallucination** : réponses contraintes au contexte récupéré ; absence de preuve → branche « information manquante ».
- **NFR-4 — Humain décideur** *(Responsible AI)* : aucun rapport finalisé sans validation humaine ; rôle de l'outil = **aide à la décision**, jamais avis juridique.
- **NFR-5 — Disclaimer** : chaque rapport porte en page de garde « decision-support, not legal advice » + date d'analyse + version de la base AI Act.
- **NFR-6 — Performance** : < 60 s par système (hors ingestion initiale de la base).
- **NFR-7 — Reproductibilité** : base versionnée ; le mappage des obligations (graphe) est déterministe ; prompts et paramètres documentés.
- **NFR-8 — Confidentialité** : données 100 % publiques ; aucune donnée client ; usage interne.
- **NFR-9 — Robustesse** : gestion des erreurs d'API / PDF / model cards (fallback, messages explicites).

---

## 7. Évaluation (honnête et mesurée — correctif council)

| Dimension | Métrique | Note méthodologique |
|---|---|---|
| Classification | **Précision / rappel par niveau** | Résultats **par classe**, pas un chiffre global (échantillon ~30, certaines classes n≈3) |
| Retrieval | Hit-rate@k | Le bon article est-il dans les top-k ? |
| **Fidélité de citation** | Faithfulness | L'article cité **soutient-il** la classification ? (échantillon manuel + LLM-as-judge) |
| Écarts | Taux de détection correcte | Sur écarts annotés du gold set |
| Performance | Temps par système | NFR-6 |

**Caveats assumés (à écrire dans le rapport) :** (1) échantillon réduit → résultats présentés comme **étude de cas**, non validation statistique ; (2) vérité-terrain **partiellement interprétative** (classification AI Act contestée entre juristes) → labels **validés par l'encadrant**, hypothèses documentées ; (3) le « score de confiance » du LLM est **indicatif, non calibré** — jamais présenté comme une probabilité.

---

## 8. Bénéfice business (condensé)

- **Pour le consultant** : supprime la partie lente (lecture du texte + croisement), recentre sur le jugement et le conseil. *Cibles à valider : ~90 % de temps en moins, ×5 systèmes/jour, 100+ h/an.*
- **Pour EY** : base de connaissances AI Act + graphe + cycle + template de rapport = **accélérateur réutilisable** qui reste après le stage, extensible à **NIST AI RMF** et **ISO 42001**.
- **Pour le client** : diagnostics de préparation plus rapides, **cités**, plus cohérents, avec feuille de route de remédiation avant l'échéance haut risque.

> Les chiffres de valeur sont des **objectifs à mesurer**, pas des résultats acquis.

---

## 9. Planning (5–6 semaines, S6 = bonus)

| Sem. | Objectif (MUST en gras) |
|---|---|
| **S1** | **KB resserrée (Art. 5, 6+Annexe III, 50, Chap. V, 9–15) + index RAG + graphe + amorce du gold set** (labels validés encadrant) |
| **S2** | **Ingestion 2 sources (registre NL + model cards HF) + étape de profilage + sorties structurées (API Claude)** |
| **S3** | **Classification RAG citée + mappage des obligations (graphe) + branchements → slice end-to-end démontrable** |
| **S4** | **Analyse d'écarts + génération du rapport (ReportLab) + porte humaine + backend FastAPI** |
| **S5** | **UI Streamlit (saisie/upload → résultat → PDF) + conteneurisation + démo interne** · (SHOULD : React · SHOULD : intégration HF MCP Server pour récupération dynamique de model cards) |
| **S6** | Évaluation complète (précision/rappel par classe + **fidélité de citation**) + guide méthodologique + soutenance + passation |

> **Jalon clé** : un système qui traverse profilage → classification → obligations → écarts → rapport **dès la fin S3** (sans UI).

**Plan B (correctif council)** : si contrainte de temps, livrer S1–S4 en **CLI/API + Streamlit minimal** ; le cœur de valeur (classification citée + obligations + écarts + rapport + évaluation) reste démontrable. React, HF MCP Server, UK ATRS, registres municipaux, system cards et AI Incident DB passent en extension.

---

## 10. Risques & mitigation

| Risque | Mitigation |
|---|---|
| KB trop volumineuse en S1 | **Périmètre resserré aux articles porteurs** (qualité > exhaustivité) |
| Trop de sources de données | **2 sources MVP** (registre NL + model cards) ; le reste en extension |
| Citations plausibles mais fausses | **Métrique de fidélité de citation (NFR-2)** |
| Éval non significative (n faible) | Résultats **par classe**, cadrés en étude de cas, labels validés |
| Ambiguïté de classification | Phrase d'usage explicite par cas + hypothèses documentées |
| Évolution réglementaire (Digital Omnibus) | **Base versionnée, échéances paramétrables, rapport daté** |
| UI chronophage (React) | **Repli Streamlit (UI MUST)** |
| Responsabilité juridique | **Disclaimer sur chaque rapport + porte de validation humaine** |

---

## 11. Prérequis

Accès API Claude (ou équivalent) · Python + Node.js · accès internet (jeux publics) · `langchain-mcp-adapters` (si FR-10) · **encadrement métier ponctuel pour valider l'interprétation des obligations AI Act et les labels du gold set**.

---

*Document de cadrage v2 — soumis pour validation par l'encadrant.*
