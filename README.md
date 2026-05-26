# Documentação Automática de Código com IA Local

Sistema de **documentação automática de projetos Python** usando **IA local** (Ollama). Escaneia arquivos, extrai estrutura, gera Markdown bilíngue e responde perguntas sobre o código.

---

## O que faz

1. **Escanear** recursivamente uma pasta de projeto Python
2. **Analisar** cada arquivo com AST — funções, classes, imports, complexidade ciclomática
3. **Gerar documentação** em Markdown para cada arquivo (bilingue: português + inglês)
4. **Chat contextual** — faz perguntas sobre o projeto e o LLM responde com base no código real
5. **File watcher** — monitora mudanças e re-gera docs automaticamente

---

## Requisitos

- Python 3.11+
- Ollama rodando localmente (modelo recomendado: `mistral:latest`)

```bash
pip install -r requirements.txt
```

## Uso

```bash
# Documentar um projeto Python inteiro
python auto_documenter.py --scan /path/to/projeto --output ./docs

# Chat com o projeto (perguntar sobre o código)
# O contexto é injetado automaticamente — é como "conversar com o código"
# (CLI chat pode ser adicionado via wrapper, o core está pronto)

# Monitorar mudanças e re-gerar docs
python file_watcher.py --path /path/to/projeto --output ./docs
```

## Métricas extraídas por arquivo

| Métrica | Descrição |
|---------|-----------|
| Funções | Nome, argumentos, docstring, linha |
| Classes | Nome, métodos, docstring |
| Imports | Dependências externas |
| Complexidade | Estimativa ciclomática (if/for/while/try) |
| Linhas | Total de statements |

## Estrutura de saída

```
docs/
├── index.md                 # sumário com linkage
├── modulo_a.md            # documento gerado por arquivo
├── modulo_b.md
└── ...
```

## Diferencial: LGPD e Zero-cloud

- O código **nunca sai da máquina** — Ollama roda local
- Documentação de projetos sensíveis sem expor para APIs externas
- Possível documentar projetos internos, governamentais ou de pesquisa sem compliance issues

## Stack

- **Python AST** — parse estático sem execução
- **Ollama API** — LLM local via HTTP
- **Markdown** — formato universal
- **watchdog** — monitoramento de filesystem

---

**Stack:** Python, AST, Ollama, Markdown
