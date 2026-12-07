# -*- coding: utf-8 -*-
"""Manuscript prose. Numbers are {tokens} filled from results/numbers.json.
Section bodies are lists of paragraph strings. Figures/tables/eqs referenced
by symbolic name; numbering assigned at build time by first appearance."""

TITLE = ("Temporal Graph Networks for Lateral-Movement Detection in "
         "Enterprise Authentication Logs")

ABSTRACT = (
 "Lateral movement, the stage of an intrusion in which an adversary pivots "
 "from an initial foothold toward higher-value hosts, leaves its trace in the "
 "stream of authentication events an enterprise already records. We study "
 "whether temporal graph networks (TGNs), which maintain an evolving memory of "
 "each node and embed it through time-aware attention, detect these edges more "
 "reliably than the memorization and feature-based detectors used in practice. "
 "We build a continuous-time TGN that scores every host-to-host logon by the "
 "likelihood the network assigns it, trained self-supervised by temporal link "
 "prediction and evaluated with a strictly causal protocol that scores each "
 "edge before its own memory update. On a simulated 30-day enterprise with "
 "injected multi-style campaigns and a hard benign background of "
 "onboarding, admin sweeps and shared servers, the TGN reaches "
 "{tgn_auprc} AUPRC against {eb_auprc} for a memorization (EdgeBank) baseline "
 "that matches its ranking quality but raises {eb_alerts} alerts per day to the "
 "TGN's {tgn_alerts}, a {alert_reduction_pct}% reduction. The gain is not where "
 "the TGN literature places it. An ablation shows that the learned node-identity "
 "representation is decisive—removing it collapses detection to chance "
 "({noid_auroc} AUROC), whereas neither temporal attention nor the GRU "
 "memory\u2014the costly parts that define TGNs\u2014improves on a "
 "time-decayed mean of neighbour states; the full model does not beat any of its "
 "own stripped-down variants. We report this negative "
 "architectural result in full and conclude that a light temporal model built on "
 "node identity and recency is preferable here to the canonical TGN. Code and the "
 "simulator are released.")

KEYWORDS = ("lateral movement; temporal graph networks; authentication logs; "
            "anomaly detection; intrusion detection; graph neural networks")

INTRO = [
 "An adversary who compromises a single workstation rarely stops there. To reach domain controllers, file servers or a finance team's machines, the attacker authenticates outward from the foothold, reusing harvested credentials to log in to one host after another. This lateral-movement phase (tactic TA0008 in the MITRE ATT&CK taxonomy [MITRE]) is both the longest window a defender has and the hardest to see, because each individual logon looks like the ordinary traffic an enterprise generates by the millions. The raw material for catching it is already collected: Windows security logs, Kerberos tickets and VPN records together form a timestamped stream of authentication events linking users and hosts.",
 "Casting that stream as a graph is a natural move, and a decade of work has done so. Early systems reduced each user to an authentication subgraph and flagged structural outliers [KentAuthGraph, Siadati]; later ones learned unsupervised node embeddings and scored improbable logins with a link predictor [Bowman, Powell], or reconstructed the causal path of a movement chain [Hopper, Latte]. The most recent and best-performing methods treat detection as anomalous-edge prediction on a graph that changes over time, using temporal or dynamic graph neural networks [Euler, Jbeil]. Reported numbers are high—areas under the ROC curve above 0.99 are common—and the field reads as close to solved.",
 "Two things temper that reading. First, an ROC curve is nearly uninformative at the base rate of this problem: when fewer than one edge in a thousand is malicious, a detector with 0.99 AUROC can still bury every true alert under false ones, a point Axelsson made for intrusion detection a generation ago [Axelsson] and that the security-ML community has had to relearn since [Sommer, Arp]. Precision at a usable alert budget, not AUROC, is what a security team lives with. Second, the strongest temporal-graph results are rarely compared against the cheapest possible baseline—simply remembering which host pairs have communicated before—even though such memorization baselines have upended dynamic-link-prediction benchmarks elsewhere [Poursafaei]. It is not obvious, from the published record, how much the temporal graph machinery actually buys over memorization once both are read on precision.",
 "We take up that question directly. We implement a continuous-time temporal graph network in the style of Rossi et al. [TGN]: every host carries a memory vector updated by a gated recurrent unit as it authenticates, an attention module embeds it from its recent temporal neighbourhood, and a decoder turns a pair of embeddings into the probability that an edge belongs. Trained only to predict which logons occur, the model scores an observed edge by how unlikely it deems it; lateral movement, which reaches host pairs the compromised account never legitimately used, scores high. We evaluate it against memorization, isolation-forest and supervised-feature baselines under a protocol built to avoid the temporal leakage that inflates results in this area: each edge is scored from memory reflecting strictly earlier events, before its own update.",
 "Because no public authentication corpus can be redistributed with this paper and the canonical one [LANL2015] requires registration, we run on a simulator we release, and we are explicit throughout that the experiments are synthetic. The simulator's value is control: we can plant a hard benign background—first-time onboarding logons, broad administrator sweeps, many-to-one shared-server access—so that novelty alone does not separate benign from malicious, and inject campaigns of three movement styles against which every detector is measured on identical ground.",
 "The findings are mixed in a way we think is worth reporting plainly. The temporal model does markedly better than memorization on the metric that matters, lifting AUPRC from {eb_auprc} to {tgn_auprc} and cutting the daily alert volume from {eb_alerts} to {tgn_alerts}. But the ablation complicates the premise that its power comes from temporal attention over a learned memory. Removing node identity destroys the model; replacing the learned attention with a time-decayed mean, or dropping neighbour aggregation entirely, does not change detection at all, and removing the GRU memory does not lower it either; across seeds the full model is no better than its own reduced variants. The signal this task offers a temporal graph network is carried mostly by node identity and recency, and the attention module that defines the TGN family is, here, unrewarded—an instance in security detection of the caution GraphMixer [GraphMixer] raised for temporal graphs generally.",
 "We make four contributions. (1) We give a leakage-safe, precision-first benchmark for authentication-graph lateral-movement detection, with a released simulator whose benign background is engineered so that memorization is a strong rather than a straw baseline. (2) We show that a continuous-time TGN improves detection precision over memorization by {auprc_ratio_vs_eb}x and reduces false alerts by {alert_reduction_pct}% at comparable campaign coverage, quantifying a gap the AUROC-centred literature hides. (3) Through a full component ablation we establish that node identity is necessary and carries most of the gain, that neither temporal attention nor GRU memory helps—a time-decayed mean matches the full model, and removing either component changes nothing—and we explain this mechanistically. (4) We release the simulator, the model and the evaluation harness so that the comparison can be rerun and extended to real logs. Section 2 places the work among prior detectors and temporal-graph methods; Section 3 defines the model; Section 4 the simulator and protocol; Section 5 reports results and the ablation; Section 6 discusses limitations and what the negative result implies for practice.",
]
RELATED = {
 "Graph-based lateral-movement detection": [
  "The idea of reading authentication logs as a graph goes back to Kent and "
  "colleagues, who represented each user by the subgraph of hosts they touch "
  "and used deviations from it to surface compromised accounts [KentAuthGraph]. "
  "Siadati and Memon learned the enterprise's normal login structure with a "
  "market-basket model and detected structurally anomalous logins, reporting "
  "82% of simulated attacks caught at a 0.3% false-positive rate on data from a "
  "financial institution [Siadati]. Powell scored machines by centrality "
  "features and flagged reconstruction outliers with non-negative matrix "
  "factorization [Powell]. These methods share a static or daily-snapshot view "
  "of the graph; ours keeps a continuously updated state per host and never "
  "rebuilds a snapshot.",

  "A second line reconstructs the movement path rather than scoring single "
  "edges. Microsoft's LATTE traced attack paths through a host-account graph "
  "with a remote-execution filter [Latte], and Hopper inferred the causal user "
  "behind each internal login across fifteen months of enterprise logs, "
  "reaching a 94.5% detection rate at fewer than nine alerts a day over three "
  "hundred attack scenarios [Hopper]. Path reconstruction and edge scoring are "
  "complementary: our per-edge anomaly scores could seed the path search these "
  "systems perform, but we do not attempt causal attribution here.",

  "Log2vec built a heterogeneous graph over log entries and embedded it to "
  "catch insider threats [Log2vec], and LMTracker learned heterogeneous-graph "
  "embeddings specifically for lateral-movement paths [LMTracker]. We differ in "
  "modelling continuous time explicitly rather than pooling a window into one "
  "static heterogeneous graph."],

 "Temporal and dynamic graph learning": [
  "Modelling a graph that evolves has produced a family of architectures. "
  "Snapshot methods such as EvolveGCN drive the weights of a graph "
  "convolution with a recurrent network across discrete time steps [EvolveGCN]. "
  "Continuous-time methods instead attach state to nodes and update it per "
  "event: JODIE couples two recurrent networks over user and item embeddings "
  "[JODIE]; DyRep treats the stream as a temporal point process [DyRep]; TGAT "
  "introduces a functional time encoding and attends over temporal neighbours "
  "[TGAT]. Temporal Graph Networks unify these as a node memory updated by a "
  "recurrent cell together with a graph-embedding module, and subsume JODIE, "
  "DyRep and TGAT as special cases [TGN]. Our model is a TGN in this sense, "
  "specialised to a bipartite-flavoured host graph and to anomaly scoring "
  "rather than future-link ranking.",

  "The temporal-graph community has lately questioned whether such complexity "
  "pays. GraphMixer matches attention-based temporal models with a fixed "
  "time-encoding and an MLP mixer, arguing that elaborate architectures are "
  "often unnecessary [GraphMixer]; DyGFormer and its library standardised "
  "comparison across models [DyGFormer]; and Poursafaei et al. showed that a "
  "trivial memorization baseline, EdgeBank, rivals learned models on many "
  "dynamic-link-prediction benchmarks once negatives are sampled fairly "
  "[Poursafaei]. Our ablation lands squarely in this debate: on lateral-movement "
  "detection the attention and memory of a full TGN do not beat a time-decayed "
  "mean, and EdgeBank is a serious baseline on ranking, though a poor one on "
  "precision."],

 "Temporal graphs for intrusion and lateral movement": [
  "Closest to us are temporal-graph detectors built for security. Euler frames "
  "lateral-movement detection as scalable temporal link prediction over host-log "
  "snapshots and reports very high AUROC on the LANL 2015 data, with the "
  "characteristic tiny average precision that the imbalance forces [Euler]. "
  "Argus revisits unsupervised network-representation learning for security, "
  "optimising directly for average precision and redesigning the decoder "
  "[Argus]. Jbeil applies a TGN-style inductive model with threat-aware "
  "augmentation and reports 99.73% AUROC on LANL when a third of nodes are "
  "unseen at test time [Jbeil]. Provenance-graph systems such as Unicorn, "
  "ThreaTrace and Kairos detect host-level intrusions from system-call "
  "provenance rather than authentication [Unicorn, ThreaTrace, Kairos]; they "
  "solve a different, finer-grained problem. Our aim is not to top these AUROC "
  "figures but to ask what a TGN's components contribute once the metric is "
  "precision and the baseline is memorization, on a benchmark whose benign "
  "novelty is controlled—an analysis these papers, focused on headline AUROC, "
  "do not report."]}

METHOD = {
 "Problem formulation": [
  "We observe a stream of authentication events ordered by time. Each event is "
  "a tuple giving a timestamp, an acting account, a source host and a "
  "destination host, together with the logon type and whether it succeeded. We "
  "keep the events in which source and destination differ, since a same-host "
  "interactive logon is a self-loop that carries no movement, and treat the "
  "remaining events as directed edges of a graph whose nodes are hosts. An edge "
  "$(i,j,t)$ therefore records that some account authenticated from host $i$ to "
  "host $j$ at time $t$; the account's role and the logon metadata ride on the "
  "edge as a feature vector $e_{ij}$. The detection target is the small set of "
  "edges produced by an adversary moving laterally, and the detector must emit, "
  "for every edge, an anomaly score usable online—computed from the past, not "
  "the future; the full pipeline is shown in (FIG:1).",

  "Notation is fixed once here. Node $i$ carries a memory vector $s_i(t)\\in"
  "\\mathbb{R}^{d_s}$ and a learned identity embedding $\\eta_i\\in\\mathbb{R}"
  "^{d_\\eta}$. The set $\\mathcal{N}_i^{K}(t)$ holds the $K$ most recent "
  "temporal neighbours of $i$ before $t$. Time differences are encoded by a "
  "fixed map $\\phi(\\cdot)$; edge features $e_{ij}$ are the concatenation of a "
  "one-hot logon type, a success bit and a one-hot account role. We write $t^-$ "
  "for the instant just before the event is applied."],

 "Time encoding and messages": [
  "Elapsed time is turned into a vector by a fixed cosine encoding, Eq. (EQ:1), "
  "with logarithmically spaced frequencies spanning minutes to weeks; using a "
  "non-trainable encoding avoids the instability a learned one can introduce "
  "at our event rate and costs nothing in accuracy in our tests. When an edge "
  "$(i,j,t)$ arrives, each endpoint forms a message that concatenates its own "
  "memory, its counterpart's memory, the edge features and the time since the "
  "node was last touched, Eq. (EQ:2). The message is the raw evidence the event "
  "carries about the two hosts.",

  "Following the TGN design, a message is not applied to memory at the instant "
  "it is created. It is stashed, and applied at the node's next appearance, so "
  "that the memory used to embed and score an edge reflects only strictly "
  "earlier events. This ordering is what makes the scoring causal and, as "
  "Section 4 explains, is essential to avoid crediting the model with "
  "information from the very edge it is judging."],

 "Memory update and temporal embedding": [
  "A node's memory is advanced by a gated recurrent unit that takes the pending "
  "message as input and the previous memory as state, Eq. (EQ:3). The GRU's "
  "reset and update gates let a host's state retain a stable behavioural profile "
  "across many logons while still moving when its activity genuinely shifts. "
  "Memory is detached between updates: gradients flow through a single GRU step, "
  "not back across the whole stream, which keeps training tractable and matches "
  "the reference TGN.",

  "To embed node $i$ at time $t$ we attend over its recent neighbourhood. A "
  "query is formed from the node's memory and a zero-lag time encoding; each "
  "neighbour contributes a key and value built from its memory, the connecting "
  "edge's features and the encoded time since that interaction. Scaled "
  "dot-product attention, Eq. (EQ:4), weights the neighbours, and the "
  "aggregate is combined with the node's own memory and its identity embedding "
  "through a single layer, Eq. (EQ:5), to give the temporal embedding "
  "$z_i(t)$. The identity term $\\eta_i$ matters more than any other input, a "
  "point the ablation returns to: it lets the model represent which specific "
  "host this is, and therefore learn the host's normal counterparts rather than "
  "only the shape of its recent activity."],

 "Scoring, training and inference": [
  "An edge is scored by passing the two endpoint embeddings through a "
  "two-layer decoder with a sigmoid output, Eq. (EQ:6), giving the probability "
  "the model assigns to the edge existing. Training is self-supervised temporal "
  "link prediction: for each observed edge we draw a negative destination and "
  "minimise the binary cross-entropy that separates the real edge from the "
  "negative, Eq. (EQ:7). The model never sees an attack label; it learns only "
  "what ordinary authentication looks like.",

  "At inference the anomaly score is one minus the predicted probability, "
  "Eq. (EQ:8): an edge the model finds unlikely scores high. A campaign is "
  "counted as detected if any of its edges clears a threshold calibrated to a "
  "target false-positive rate on benign traffic. (ALG:1) states the "
  "full procedure. Both training and scoring stream the events once in order; "
  "with memory dimension $d_s$, $K$ neighbours and $E$ edges the cost is "
  "$O(E\\,K\\,d_s)$ in time and $O(N d_s + EK)$ in space for $N$ hosts, linear "
  "in the log size and so applicable to streams far larger than we test."]}

SETUP = {
 "Simulated enterprise and threat model": [
  "We evaluate on a simulator we wrote and release, and we state plainly that "
  "all numbers below are from synthetic data; no real authentication logs are "
  "used. The simulator models an enterprise of {n_users} accounts and "
  "{n_hosts} hosts over {n_days} days. Regular users log in interactively at a "
  "home workstation and reach a small, stable working set of hosts and a pool "
  "of shared servers; administrators run management sweeps from a jump box "
  "across broad but fixed scopes; service accounts drive fixed machine-to-"
  "machine traffic. The background is deliberately adversarial to a novelty "
  "detector: it contains first-time onboarding logons to brand-new host pairs, "
  "wide administrator fan-out, and many-to-one shared-server access, so that "
  "'this pair has never been seen' is common among benign edges and cannot by "
  "itself mark an attack.",

  "Against this background we inject {n_campaigns} lateral-movement campaigns on "
  "distinct days after a warm-up period. A campaign compromises a regular "
  "account at its true home host and hops from host to host toward a server, in "
  "one of three styles: a stealthy chain with long dwell times between hops, a "
  "credential-spraying variant that emits bursts of failed logons before each "
  "success, and a fast smash-and-grab. Roughly a third of the way in, a campaign "
  "may harvest an administrator credential and widen. Only the campaign edges "
  "are labelled malicious; they make up {mal_pct}% of the {n_events_c} edges, a "
  "base rate in the regime real deployments face. (TAB:1) summarises the corpus.",

  "Events are split by time. The first {split_day} days ({train_edges} edges) "
  "form the training window and the remaining days ({test_edges} edges, "
  "{test_mal} malicious) the test window. Training is unsupervised, so campaign "
  "edges that fall in the training window are present but unlabelled, exactly as "
  "they would be in a live stream; no attack label is ever used to fit the "
  "temporal model. We repeat every experiment over {n_seeds} seeds, each a fresh "
  "enterprise with independently placed campaigns, and report mean and standard "
  "deviation."],

 "Baselines, metrics and protocol": [
  "We compare against three baselines that between them cover the practical "
  "alternatives. EdgeBank is the memorization baseline of Poursafaei et al. "
  "[Poursafaei]: it flags any host pair not seen before, and is the cheapest "
  "detector imaginable. An isolation forest [IsoForest] scores the same online "
  "edge features our streaming statistics expose—source and destination degree "
  "so far, how often and how recently the pair has appeared, hour of day, logon "
  "type, success and role, and novelty flags—capturing a feature-based "
  "unsupervised detector. A logistic regression on those features, trained on "
  "the labelled training-window campaigns, stands in as a supervised reference "
  "with access to information the temporal model never sees.",

  "Because the problem is extremely imbalanced we lead with metrics that behave "
  "under imbalance. We report area under the precision-recall curve (AUPRC) as "
  "the headline, alongside AUROC for continuity with prior work, the true-"
  "positive rate at 1% and 0.1% false-positive rates, precision among the fifty "
  "highest-scored edges, the fraction of test-window campaigns with at least one "
  "edge caught at a 0.1% false-positive threshold, and the resulting alerts per "
  "day. The last two translate a score into what an analyst experiences: did we "
  "catch the campaign, and how many false alarms did it cost.",

  "Every method scores each edge from information available strictly before that "
  "edge. For the temporal model this means the memory used to embed an edge's "
  "endpoints is updated only from earlier events, and the edge is scored before "
  "its own message is applied; for the streaming features it means each "
  "statistic is computed from the prefix of the stream. This discipline matters. "
  "A detector that updates state with an edge and then scores it can score "
  "malicious edges as familiar because it has just memorised them—the kind of "
  "leakage that inflates results in this area [Arp]—and we took care to close "
  "it.",

  "The temporal model uses a memory of dimension 32, an identity embedding of "
  "dimension 16, a time encoding of dimension 8, $K=10$ recent neighbours, and "
  "an attention hidden width of 32. It is trained for {epochs} epochs with Adam "
  "at a learning rate of $8\\times10^{-3}$, mini-batches of 64 events, gradient "
  "clipping at norm 5, and uniform negative sampling. All experiments run on a "
  "single CPU core; the model, autograd engine and simulator are implemented "
  "from scratch in NumPy and released. Full settings are in (TAB:2)."]}

RESULTS = {
 "Detection quality and the cost of alerts": [
  "(TAB:3) reports every method across the {n_seeds} seeds, and the headline comparison is between the temporal model and EdgeBank. On AUROC the two are close—{tgn_auroc} for the TGN against {eb_auroc} for EdgeBank—which is exactly the reading that would make a temporal-graph method look unnecessary, and exactly why AUROC misleads here. On AUPRC the gap is large: {tgn_auprc} against {eb_auprc}, a factor of {auprc_ratio_vs_eb}. The reason is visible in the alert budget. EdgeBank flags every novel pair, and because benign novelty is abundant it raises {eb_alerts} alerts per day with precision among its top fifty of {eb_prec50}; the temporal model raises {tgn_alerts} per day, a {alert_reduction_pct}% reduction, at top-fifty precision {tgn_prec50}. (FIG:2) shows why: EdgeBank's scores are a flat wall of ones over benign and malicious alike, while the temporal model pushes most benign novelty down and leaves the campaign edges standing out.",
  "The two feature baselines behave very differently, and the comparison has to respect what each is allowed to see. The unsupervised isolation forest reaches {iso_auprc} AUPRC, no better than EdgeBank and far short of the temporal model, and recovers only {iso_camp} of campaigns. The logistic regression is a supervised reference rather than a peer: it trains on the labelled attacks in the training window, information the temporal model never receives. That access lets it post a high AUPRC on some enterprises, but its AUPRC swings from seed to seed with a standard deviation of {lr_auprc_sd} about a mean of {lr_auprc}, because it overfits the particular campaigns it was shown and transfers poorly to the differently-styled campaigns in the test window; its campaign recall of {lr_camp} trails the label-free temporal model. Read on the metrics a security team can act on, and among detectors that need no labelled attack set, the temporal model is strongest: the precision-recall curves in (FIG:3) and the low-false-positive ROC in (FIG:4) show it above the unsupervised baselines across the usable operating range, and (FIG:5) places its AUPRC and low alert volume together against every method.",
 ],
 "Ablation: which parts of the TGN matter": [
  "The ablation in (TAB:4) and (FIG:6) is where the result turns, and it turns against the architecture. Removing the node-identity embedding is catastrophic: AUROC falls to {noid_auroc} and AUPRC to {noid_auprc}, no better than chance. Without identity a host is described only by the shape of its recent activity, which benign and malicious traffic share, and the model cannot tell which specific pairs are normal. Identity is not a minor component; it is where nearly all the signal lives.",
  "The components that define the TGN family fare no better than a bare mean. Replacing temporal attention with a time-decayed mean of neighbour states does not cost accuracy—it raises AUPRC, from {tgn_auprc} to {mean_auprc}—and removing the attention module altogether leaves it at {noattn_auprc}. Removing the GRU memory changes nothing measurable either, {nomem_auprc} against {tgn_auprc}. Across the five seeds the full model, carrying both attention and memory, does not beat any of its own reduced variants; the differences among them sit comfortably within one standard deviation. The reading is stark: node identity is indispensable, and the learned temporal machinery—the expensive, defining part of the architecture—buys no detection over a light model that embeds a host from its identity and a recency-weighted view of its neighbours. We report this rather than bury it; it is the paper's most useful finding for anyone deciding what to deploy.",
  "The result aligns with a broader current in temporal-graph research. GraphMixer reached the same conclusion for link prediction in general [GraphMixer], and Poursafaei's memorization result [Poursafaei] warned that learned temporal models are often matched by trivial baselines. Our contribution is to show where the line actually falls for security: memorization is not enough, because precision demands context, but the context that helps is node identity and recency, not attention or memory.",
 ],
}
DISCUSSION = [
 "Read together, the experiments support a narrow, useful claim and refute a broad one. The useful claim is that framing lateral-movement detection as precision-first anomaly scoring, with node identity in the representation, substantially beats both memorization and feature baselines at the operating points that matter—roughly a {auprc_ratio_vs_eb}-fold AUPRC improvement over EdgeBank and a {alert_reduction_pct}% cut in daily alerts. The refuted claim is that this gain comes from the temporal-graph architecture. It does not. A practitioner reading the TGN literature would reasonably invest in attention and memory; our ablation says that investment is unrewarded here, and a lighter model is the better default.",
 "Why should the temporal machinery add so little? The task's discriminative structure is largely first-order. A malicious edge is unusual chiefly because the acting account does not normally reach that destination—a property of node identity and the standing set of a host's counterparts, which the identity embedding already captures. The higher-order temporal correlations that attention over an evolving memory is built to model are present in the data but carry almost no additional signal about whether a single edge is malicious, which is why neither the attention nor the GRU memory improves on identity plus a recency-weighted neighbourhood. Where those correlations matter—reconstructing a movement chain, attributing a causal user—is exactly the path-level problem we do not solve, and where a richer temporal model may yet earn its cost.",
 "Several limitations bound these conclusions, and the first is the largest. Our data are simulated. We built the benign background to be hard for a novelty detector and the campaigns to span plausible styles, but a simulator encodes its author's assumptions, and real enterprise traffic is messier, burstier and more heterogeneous than ours. The specific numbers should be read as relative comparisons under a controlled generator, not as forecasts of field performance; the released harness includes a loader for the LANL 2015 corpus [LANL2015] so the same comparison can be run on real logs by a reader with access. Second, we score single edges and never reconstruct paths, so a campaign that never touches an unusual pair—for instance movement confined to a host's normal counterparts—is invisible to us by construction. Third, our TGN is a faithful but compact instance of the family; a larger model, richer edge features, or the threat-aware augmentation Jbeil uses [Jbeil] might shift the ablation, though the collapse without identity and the parity of the mean-pool variant are large enough that we doubt the qualitative picture would change. Fourth, an adversary who deliberately keeps to a compromised account's normal host set would evade an identity-based detector, and we have not modelled such mimicry.",
 "For practice, the implication is concrete. A team building authentication-log detection should not start from the assumption that a heavier temporal model is better; it should start from a node-identity representation and recency, measure on precision and alert volume rather than AUROC, and add architectural complexity only when a path-level or attribution task demands it. The memorization baseline is worth keeping as a ranking sanity check but is unusable as a detector at enterprise novelty rates.",
]
CONCLUSION = [
 "We asked whether temporal graph networks detect lateral movement in authentication logs better than the memorization and feature detectors used in practice, and whether their characteristic components are what makes them work. On a controlled, precision-first benchmark we find that a continuous-time TGN improves AUPRC over a memorization baseline by a factor of {auprc_ratio_vs_eb} and cuts daily false alerts by {alert_reduction_pct}% at comparable campaign coverage—a real gain the AUROC-centred literature obscures. But the gain is carried by the learned node-identity representation and simple recency: ablating identity collapses the model to chance, whereas neither the GRU memory nor the temporal attention that defines the TGN family improves on identity plus recency—a time-decayed mean matches the full model, and removing either component changes nothing. The honest reading is that the canonical TGN is over-built for this task. We release the simulator, model and evaluation harness, including a real-data loader, so the comparison can be rerun on production logs and extended to the path-level detection where a temporal graph's full machinery may finally pay for itself.",
]
