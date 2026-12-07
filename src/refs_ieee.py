# -*- coding: utf-8 -*-
"""References in IEEE numeric style (journal requirement). Keys match [Key]
markers in the prose; numbers are assigned by first citation at build time.
Bibliographic content is unchanged from the submitted version; only the style
was converted. *...* marks italics."""
REFS = {
 "MITRE": 'MITRE Corporation, "Lateral Movement, Tactic TA0008," *MITRE ATT&CK for Enterprise*. [Online]. Available: https://attack.mitre.org/tactics/TA0008/ (accessed Sep. 15, 2026).',
 "KentAuthGraph": 'A. D. Kent, L. M. Liebrock, and J. C. Neil, "Authentication graphs: Analyzing user behavior within an enterprise network," *Comput. Secur.*, vol. 48, pp. 150–166, 2015, doi: 10.1016/j.cose.2014.09.001.',
 "Siadati": 'H. Siadati and N. Memon, "Detecting structurally anomalous logins within enterprise networks," in *Proc. ACM SIGSAC Conf. Comput. Commun. Secur. (CCS)*, Dallas, TX, USA, 2017, pp. 1273–1284, doi: 10.1145/3133956.3134003.',
 "Bowman": 'B. Bowman, C. Laprade, Y. Ji, and H. H. Huang, "Detecting lateral movement in enterprise computer networks with unsupervised graph AI," in *Proc. 23rd Int. Symp. Res. Attacks, Intrusions Defenses (RAID)*, San Sebastian, Spain, 2020, pp. 257–268.',
 "Powell": 'B. A. Powell, "Detecting malicious logins as graph anomalies," *J. Inf. Secur. Appl.*, vol. 54, Art. no. 102557, 2020, doi: 10.1016/j.jisa.2020.102557.',
 "Hopper": 'G. Ho, M. Dhiman, D. Akhawe, V. Paxson, S. Savage, G. M. Voelker, and D. Wagner, "Hopper: Modeling and detecting lateral movement," in *Proc. 30th USENIX Secur. Symp.*, 2021, pp. 3093–3110.',
 "Latte": 'Q. Liu, J. W. Stokes, R. Mead, T. Burrell, I. Hellen, J. Lambert, A. Marochko, and W. Cui, "Latte: Large-scale lateral movement detection," in *Proc. IEEE Mil. Commun. Conf. (MILCOM)*, Los Angeles, CA, USA, 2018, pp. 1–6, doi: 10.1109/MILCOM.2018.8599748.',
 "Log2vec": 'F. Liu, Y. Wen, D. Zhang, X. Jiang, X. Xing, and D. Meng, "Log2vec: A heterogeneous graph embedding based approach for detecting cyber threats within enterprise," in *Proc. ACM SIGSAC Conf. Comput. Commun. Secur. (CCS)*, London, U.K., 2019, pp. 1777–1794, doi: 10.1145/3319535.3363224.',
 "LMTracker": 'Y. Fang, C. Wang, Z. Fang, and C. Huang, "LMTracker: Lateral movement path detection based on heterogeneous graph embedding," *Neurocomputing*, vol. 474, pp. 37–47, 2022, doi: 10.1016/j.neucom.2021.12.026.',
 "Euler": 'I. J. King and H. H. Huang, "Euler: Detecting network lateral movement via scalable temporal link prediction," *ACM Trans. Priv. Secur.*, vol. 26, pp. 1–36, 2023, doi: 10.1145/3588771.',
 "Jbeil": 'J. Khoury, D. Klisura, H. Zanddizari, G. De La Torre Parra, P. Najafirad, and E. Bou-Harb, "Jbeil: Temporal graph-based inductive learning to infer lateral movement in evolving enterprise networks," in *Proc. IEEE Symp. Secur. Privacy (S&P)*, San Francisco, CA, USA, 2024, pp. 3644–3660, doi: 10.1109/SP54263.2024.00009.',
 "Argus": 'J. Xu, X. Shu, and Z. Li, "Understanding and bridging the gap between unsupervised network representation learning and security analytics," in *Proc. IEEE Symp. Secur. Privacy (S&P)*, San Francisco, CA, USA, 2024.',
 "Unicorn": 'X. Han, T. Pasquier, A. Bates, J. Mickens, and M. Seltzer, "UNICORN: Runtime provenance-based detector for advanced persistent threats," in *Proc. Netw. Distrib. Syst. Secur. Symp. (NDSS)*, San Diego, CA, USA, 2020, doi: 10.14722/ndss.2020.24046.',
 "ThreaTrace": 'S. Wang, Z. Wang, T. Zhou, H. Sun, X. Yin, D. Han, H. Zhang, X. Shi, and J. Yang, "THREATRACE: Detecting and tracing host-based threats in node level through provenance graph learning," *IEEE Trans. Inf. Forensics Secur.*, vol. 17, pp. 3972–3987, 2022, doi: 10.1109/TIFS.2022.3208815.',
 "Kairos": 'Z. Cheng, Q. Lv, J. Liang, Y. Wang, D. Sun, T. Pasquier, and X. Han, "Kairos: Practical intrusion detection and investigation using whole-system provenance," in *Proc. IEEE Symp. Secur. Privacy (S&P)*, San Francisco, CA, USA, 2024, pp. 3533–3551.',
 "TGN": 'E. Rossi, B. Chamberlain, F. Frasca, D. Eynard, F. Monti, and M. Bronstein, "Temporal graph networks for deep learning on dynamic graphs," 2020, *arXiv:2006.10637*.',
 "JODIE": 'S. Kumar, X. Zhang, and J. Leskovec, "Predicting dynamic embedding trajectory in temporal interaction networks," in *Proc. 25th ACM SIGKDD Int. Conf. Knowl. Discov. Data Min.*, Anchorage, AK, USA, 2019, pp. 1269–1278, doi: 10.1145/3292500.3330895.',
 "DyRep": 'R. Trivedi, M. Farajtabar, P. Biswal, and H. Zha, "DyRep: Learning representations over dynamic graphs," in *Proc. 7th Int. Conf. Learn. Represent. (ICLR)*, New Orleans, LA, USA, 2019.',
 "TGAT": 'D. Xu, C. Ruan, E. Korpeoglu, S. Kumar, and K. Achan, "Inductive representation learning on temporal graphs," in *Proc. 8th Int. Conf. Learn. Represent. (ICLR)*, Addis Ababa, Ethiopia, 2020.',
 "EvolveGCN": 'A. Pareja, G. Domeniconi, J. Chen, T. Ma, T. Suzumura, H. Kanezashi, T. Kaler, T. B. Schardl, and C. E. Leiserson, "EvolveGCN: Evolving graph convolutional networks for dynamic graphs," in *Proc. AAAI Conf. Artif. Intell.*, vol. 34, New York, NY, USA, 2020, pp. 5363–5370, doi: 10.1609/aaai.v34i04.5984.',
 "GraphMixer": 'W. Cong, S. Zhang, J. Kang, B. Yuan, H. Wu, X. Zhou, H. Tong, and M. Mahdavi, "Do we really need complicated model architectures for temporal networks?" in *Proc. 11th Int. Conf. Learn. Represent. (ICLR)*, Kigali, Rwanda, 2023.',
 "DyGFormer": 'L. Yu, L. Sun, B. Du, and W. Lv, "Towards better dynamic graph learning: New architecture and unified library," in *Adv. Neural Inf. Process. Syst. (NeurIPS)*, vol. 36, New Orleans, LA, USA, 2023, pp. 67686–67700.',
 "Poursafaei": 'F. Poursafaei, S. Huang, K. Pelrine, and R. Rabbany, "Towards better evaluation for dynamic link prediction," in *Adv. Neural Inf. Process. Syst. (NeurIPS) Datasets Benchmarks Track*, vol. 35, New Orleans, LA, USA, 2022, pp. 32928–32941.',
 "Axelsson": 'S. Axelsson, "The base-rate fallacy and the difficulty of intrusion detection," *ACM Trans. Inf. Syst. Secur.*, vol. 3, no. 3, pp. 186–205, 2000, doi: 10.1145/357830.357849.',
 "Sommer": 'R. Sommer and V. Paxson, "Outside the closed world: On using machine learning for network intrusion detection," in *Proc. IEEE Symp. Secur. Privacy (S&P)*, Oakland, CA, USA, 2010, pp. 305–316, doi: 10.1109/SP.2010.25.',
 "Arp": 'D. Arp, E. Quiring, F. Pendlebury, A. Warnecke, F. Pierazzi, C. Wressnegger, L. Cavallaro, and K. Rieck, "Dos and don\'ts of machine learning in computer security," in *Proc. 31st USENIX Secur. Symp.*, Boston, MA, USA, 2022, pp. 3971–3988.',
 "IsoForest": 'F. T. Liu, K. M. Ting, and Z.-H. Zhou, "Isolation forest," in *Proc. 8th IEEE Int. Conf. Data Min. (ICDM)*, Pisa, Italy, 2008, pp. 413–422, doi: 10.1109/ICDM.2008.17.',
 "LANL2015": 'A. D. Kent, "Comprehensive, multi-source cyber-security events data set," Los Alamos Nat. Lab., Los Alamos, NM, USA, 2015, doi: 10.17021/1179829.',
 "Cho": 'K. Cho, B. van Merriënboer, C. Gulcehre, D. Bahdanau, F. Bougares, H. Schwenk, and Y. Bengio, "Learning phrase representations using RNN encoder–decoder for statistical machine translation," in *Proc. Conf. Empir. Methods Nat. Lang. Process. (EMNLP)*, Doha, Qatar, 2014, pp. 1724–1734, doi: 10.3115/v1/D14-1179.',
 "Kingma": 'D. P. Kingma and J. Ba, "Adam: A method for stochastic optimization," in *Proc. 3rd Int. Conf. Learn. Represent. (ICLR)*, San Diego, CA, USA, 2015.',
}
