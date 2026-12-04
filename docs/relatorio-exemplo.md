# SOC Copilot — relatório de avaliação

Execução UTC: 2026-11-13T16:38:53.811398+00:00
Dataset SHA-256: `36a7e2c4feda373fbfba61da620b4a0808899b91f8d67a9841192c60d96f945f`
Embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` · top-k: 5 · agente: False
Chunks indexados: 444

> Relatório calculado por execução real. O modo extractive é um baseline de evidências, não um LLM generativo.
> Similaridade não mede veracidade. Este conjunto sintético é um smoke test, não prova de prontidão para produção.

| Métrica | Resultado |
|---|---:|
| Hit de recuperação | 100.0% |
| Hit de citação na resposta | 95.0% |
| Similaridade média | 0.761 |
| Score médio (50% hit + 50% similaridade) | 0.855 |
| Erros / casos | 0 / 20 |

| Caso | Recuperação | Citação | Similaridade | Score | Provedor | Erro |
|---|---:|---:|---:|---:|---|---|
| q01 | 1 | 1 | 0.863 | 0.932 | extractive |  |
| q02 | 1 | 1 | 0.867 | 0.933 | extractive |  |
| q03 | 1 | 1 | 0.730 | 0.865 | extractive |  |
| q04 | 1 | 0 | 0.213 | 0.106 | extractive |  |
| q05 | 1 | 1 | 0.756 | 0.878 | extractive |  |
| q06 | 1 | 1 | 0.754 | 0.877 | extractive |  |
| q07 | 1 | 1 | 0.945 | 0.973 | extractive |  |
| q08 | 1 | 1 | 0.439 | 0.719 | extractive |  |
| q09 | 1 | 1 | 0.845 | 0.922 | extractive |  |
| q10 | 1 | 1 | 0.848 | 0.924 | extractive |  |
| q11 | 1 | 1 | 0.835 | 0.918 | extractive |  |
| q12 | 1 | 1 | 0.833 | 0.917 | extractive |  |
| q13 | 1 | 1 | 0.786 | 0.893 | extractive |  |
| q14 | 1 | 1 | 0.790 | 0.895 | extractive |  |
| q15 | 1 | 1 | 0.878 | 0.939 | extractive |  |
| q16 | 1 | 1 | 0.878 | 0.939 | extractive |  |
| q17 | 1 | 1 | 0.730 | 0.865 | extractive |  |
| q18 | 1 | 1 | 0.731 | 0.866 | extractive |  |
| q19 | 1 | 1 | 0.736 | 0.868 | extractive |  |
| q20 | 1 | 1 | 0.753 | 0.877 | extractive |  |

## q01

Pergunta: O que ocorreu no evento LAB-SSH-001 de origem 192.0.2.1?

Esperado: Falha de autenticação SSH para usuário admin; acesso negado. Origem 192.0.2.1.

Resposta: Evidência mais próxima encontrada: de autenticação SSH para usuário admin; acesso negado. Origem 192.0.2.1. Cenário sintético LAB-SSH-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 1 · 2026-11-01T00:00:00Z · `LAB-SSH-001`

## q02

Pergunta: O que ocorreu no evento LAB-SSH-010 de origem 192.0.2.10?

Esperado: Falha de autenticação SSH para usuário admin; acesso negado. Origem 192.0.2.10.

Resposta: Evidência mais próxima encontrada: lha de autenticação SSH para usuário admin; acesso negado. Origem 192.0.2.10. Cenário sintético LAB-SSH-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 10 · 2026-11-01T02:15:00Z · `LAB-SSH-010`

## q03

Pergunta: O que ocorreu no evento LAB-SUDO-001 de origem 192.0.2.21?

Esperado: Escalação de privilégio via sudo pelo usuário operador; ação permitida. Origem 192.0.2.21.

Resposta: Evidência mais próxima encontrada: .description=Escalação de privilégio via sudo pelo usuário operador; ação permitida. Origem 192.0.2.21. Cenário sintético LAB-SUDO-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 21 · 2026-11-01T05:00:00Z · `LAB-SUDO-001`

## q04

Pergunta: O que ocorreu no evento LAB-SUDO-010 de origem 192.0.2.30?

Esperado: Escalação de privilégio via sudo pelo usuário operador; ação permitida. Origem 192.0.2.30.

Resposta: Evidência mais próxima encontrada: description=Firewall bloqueou varredura de portas TCP 22, 80 e 443. Origem 192.0.2.87. Cenário sintético LAB-SCAN-007. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 87 · 2026-11-01T21:30:00Z · `LAB-SCAN-007`

## q05

Pergunta: O que ocorreu no evento LAB-FIM-001 de origem 192.0.2.41?

Esperado: Integridade de arquivo: /etc/ssh/sshd_config foi modificado. Origem 192.0.2.41.

Resposta: Evidência mais próxima encontrada: | rule.description=Integridade de arquivo: /etc/ssh/sshd_config foi modificado. Origem 192.0.2.41. Cenário sintético LAB-FIM-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 41 · 2026-11-01T10:00:00Z · `LAB-FIM-001`

## q06

Pergunta: O que ocorreu no evento LAB-FIM-010 de origem 192.0.2.50?

Esperado: Integridade de arquivo: /etc/ssh/sshd_config foi modificado. Origem 192.0.2.50.

Resposta: Evidência mais próxima encontrada: | rule.description=Integridade de arquivo: /etc/ssh/sshd_config foi modificado. Origem 192.0.2.50. Cenário sintético LAB-FIM-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 50 · 2026-11-01T12:15:00Z · `LAB-FIM-010`

## q07

Pergunta: O que ocorreu no evento LAB-MALWARE-001 de origem 192.0.2.61?

Esperado: Antivírus detectou arquivo EICAR de teste em C:/Lab/eicar.txt; quarentena. Origem 192.0.2.61.

Resposta: Evidência mais próxima encontrada: Antivírus detectou arquivo EICAR de teste em C:/Lab/eicar.txt; quarentena. Origem 192.0.2.61. Cenário sintético LAB-MALWARE-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 61 · 2026-11-01T15:00:00Z · `LAB-MALWARE-001`

## q08

Pergunta: O que ocorreu no evento LAB-MALWARE-010 de origem 192.0.2.70?

Esperado: Antivírus detectou arquivo EICAR de teste em C:/Lab/eicar.txt; quarentena. Origem 192.0.2.70.

Resposta: Evidência mais próxima encontrada: LAB-MALWARE-010 [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 70 · 2026-11-01T17:15:00Z · `LAB-MALWARE-010`

## q09

Pergunta: O que ocorreu no evento LAB-SCAN-001 de origem 192.0.2.81?

Esperado: Firewall bloqueou varredura de portas TCP 22, 80 e 443. Origem 192.0.2.81.

Resposta: Evidência mais próxima encontrada: description=Firewall bloqueou varredura de portas TCP 22, 80 e 443. Origem 192.0.2.81. Cenário sintético LAB-SCAN-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 81 · 2026-11-01T20:00:00Z · `LAB-SCAN-001`

## q10

Pergunta: O que ocorreu no evento LAB-SCAN-010 de origem 192.0.2.90?

Esperado: Firewall bloqueou varredura de portas TCP 22, 80 e 443. Origem 192.0.2.90.

Resposta: Evidência mais próxima encontrada: description=Firewall bloqueou varredura de portas TCP 22, 80 e 443. Origem 192.0.2.90. Cenário sintético LAB-SCAN-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 90 · 2026-11-01T22:15:00Z · `LAB-SCAN-010`

## q11

Pergunta: O que ocorreu no evento LAB-ACCOUNT-001 de origem 192.0.2.101?

Esperado: Conta de laboratório backup_svc criada no host Windows. Origem 192.0.2.101.

Resposta: Evidência mais próxima encontrada: =Conta de laboratório backup_svc criada no host Windows. Origem 192.0.2.101. Cenário sintético LAB-ACCOUNT-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 101 · 2026-11-02T01:00:00Z · `LAB-ACCOUNT-001`

## q12

Pergunta: O que ocorreu no evento LAB-ACCOUNT-010 de origem 192.0.2.110?

Esperado: Conta de laboratório backup_svc criada no host Windows. Origem 192.0.2.110.

Resposta: Evidência mais próxima encontrada: =Conta de laboratório backup_svc criada no host Windows. Origem 192.0.2.110. Cenário sintético LAB-ACCOUNT-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/wazuh_alerts.json` · registro 110 · 2026-11-02T03:15:00Z · `LAB-ACCOUNT-010`

## q13

Pergunta: O que ocorreu no evento LAB-SQLI-001 de origem 192.0.2.121?

Esperado: DVWA: tentativa de SQL injection em /vulnerabilities/sqli/; HTTP 200. Origem 192.0.2.121.

Resposta: Evidência mais próxima encontrada: tentativa de SQL injection em /vulnerabilities/sqli/; HTTP 200. Origem 192.0.2.121. Cenário sintético LAB-SQLI-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 1 · 2026-11-02T06:00:00Z · `LAB-SQLI-001`

## q14

Pergunta: O que ocorreu no evento LAB-SQLI-010 de origem 192.0.2.130?

Esperado: DVWA: tentativa de SQL injection em /vulnerabilities/sqli/; HTTP 200. Origem 192.0.2.130.

Resposta: Evidência mais próxima encontrada: tentativa de SQL injection em /vulnerabilities/sqli/; HTTP 200. Origem 192.0.2.130. Cenário sintético LAB-SQLI-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 10 · 2026-11-02T08:15:00Z · `LAB-SQLI-010`

## q15

Pergunta: O que ocorreu no evento LAB-XSS-001 de origem 192.0.2.141?

Esperado: DVWA: marcador de XSS refletido em /vulnerabilities/xss_r/; HTTP 200. Origem 192.0.2.141.

Resposta: Evidência mais próxima encontrada: message=DVWA: marcador de XSS refletido em /vulnerabilities/xss_r/; HTTP 200. Origem 192.0.2.141. Cenário sintético LAB-XSS-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 21 · 2026-11-02T11:00:00Z · `LAB-XSS-001`

## q16

Pergunta: O que ocorreu no evento LAB-XSS-010 de origem 192.0.2.150?

Esperado: DVWA: marcador de XSS refletido em /vulnerabilities/xss_r/; HTTP 200. Origem 192.0.2.150.

Resposta: Evidência mais próxima encontrada: message=DVWA: marcador de XSS refletido em /vulnerabilities/xss_r/; HTTP 200. Origem 192.0.2.150. Cenário sintético LAB-XSS-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 30 · 2026-11-02T13:15:00Z · `LAB-XSS-010`

## q17

Pergunta: O que ocorreu no evento LAB-BRUTE-001 de origem 192.0.2.161?

Esperado: DVWA: falha de login repetida em /vulnerabilities/brute/; HTTP 401. Origem 192.0.2.161.

Resposta: Evidência mais próxima encontrada: : falha de login repetida em /vulnerabilities/brute/; HTTP 401. Origem 192.0.2.161. Cenário sintético LAB-BRUTE-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 41 · 2026-11-02T16:00:00Z · `LAB-BRUTE-001`

## q18

Pergunta: O que ocorreu no evento LAB-BRUTE-010 de origem 192.0.2.170?

Esperado: DVWA: falha de login repetida em /vulnerabilities/brute/; HTTP 401. Origem 192.0.2.170.

Resposta: Evidência mais próxima encontrada: : falha de login repetida em /vulnerabilities/brute/; HTTP 401. Origem 192.0.2.170. Cenário sintético LAB-BRUTE-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 50 · 2026-11-02T18:15:00Z · `LAB-BRUTE-010`

## q19

Pergunta: O que ocorreu no evento LAB-UPLOAD-001 de origem 192.0.2.181?

Esperado: DVWA: upload de arquivo teste.php em /vulnerabilities/upload/; HTTP 403. Origem 192.0.2.181.

Resposta: Evidência mais próxima encontrada: : upload de arquivo teste.php em /vulnerabilities/upload/; HTTP 403. Origem 192.0.2.181. Cenário sintético LAB-UPLOAD-001. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 61 · 2026-11-02T21:00:00Z · `LAB-UPLOAD-001`

## q20

Pergunta: O que ocorreu no evento LAB-UPLOAD-010 de origem 192.0.2.190?

Esperado: DVWA: upload de arquivo teste.php em /vulnerabilities/upload/; HTTP 403. Origem 192.0.2.190.

Resposta: Evidência mais próxima encontrada: : upload de arquivo teste.php em /vulnerabilities/upload/; HTTP 403. Origem 192.0.2.190. Cenário sintético LAB-UPLOAD-010. [S1]

Modelo: `extractive/evidence-baseline-v1`
Avisos: nenhum
- [S1] `samples/dvwa_alerts.csv` · registro 70 · 2026-11-02T23:15:00Z · `LAB-UPLOAD-010`
