#!/usr/bin/env python3
"""
auto_documenter.py
Sistema de documentação automática de código Python com IA local via Ollama.
Escaneia projetos, extrai estrutura (funções, classes, variáveis),
gera documentação em Markdown e permite conversar com o código via chat contextual.
"""
import os, sys, json, ast, requests, textwrap
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
MODEL       = os.getenv("OLLAMA_MODEL", "mistral:latest")


class CodeAnalyzer:
    """Analise AST de arquivos Python — extrai funcoes, classes, complexidade."""

    def __init__(self, root: Path):
        self.root = root
        self.files = []

    def scan(self):
        """Escaneia todos os .py recursivamente."""
        self.files = sorted(self.root.rglob("*.py"))
        return self.files

    def parse(self, path: Path) -> dict:
        """Extrai estrutura de um arquivo Python."""
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            return {"erro": "sintaxe invalida"}

        funcs = []
        classes = []
        imports = []
        complexity = 0

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                funcs.append({
                    "name": node.name,
                    "args": [a.arg for a in node.args.args],
                    "docstring": ast.get_docstring(node) or "",
                    "lineno": node.lineno,
                })
                complexity += self._count_branches(node)
            elif isinstance(node, ast.ClassDef):
                methods = [m.name for m in node.body if isinstance(m, ast.FunctionDef)]
                classes.append({
                    "name": node.name,
                    "methods": methods,
                    "docstring": ast.get_docstring(node) or "",
                    "lineno": node.lineno,
                })
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    imports.append(alias.name)

        return {
            "path": str(path.relative_to(self.root)),
            "funcs": funcs,
            "classes": classes,
            "imports": list(set(imports)),
            "complexity": complexity,
            "lines": len(tree.body),
        }

    @staticmethod
    def _count_branches(node) -> int:
        """Conta if/for/while/try para estimativa de complexidade ciclomatica."""
        count = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With)):
                count += 1
        return count


def chat_with_ollama(messages: list, temperature=0.3, max_tokens=2500) -> tuple:
    """Envia mensagens para Ollama local."""
    try:
        resp = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={"model": MODEL, "messages": messages,
                  "options": {"temperature": temperature, "num_predict": max_tokens, "top_p": 0.8},
                  "stream": False},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"], True
    except Exception as e:
        return f"[ERRO Ollama] {e}", False


def generate_doc_for_file(analysis: dict) -> str:
    """Pede ao Ollama que gere documentação Markdown para um arquivo."""
    prompt = f"""Voce e um engenheiro de software sênior. Gere documentacao Markdown
para este arquivo Python em Portugues e Ingles (secao bilingue).

Arquivo: {analysis['path']}
Funcoes: {len(analysis['funcs'])}
Classes: {len(analysis['classes'])}
Complexidade estimada: {analysis['complexity']}

Estrutura:
- funcs: {[f['name'] for f in analysis['funcs']]}
- classes: {[c['name'] for c in analysis['classes']]}
- imports: {analysis['imports']}

Gere:
1. Titulo e resumo do proposito
2. Funcoes com parametros e retorno
3. Classes com metodos
4. Fluxo de execucao (se aplicavel)
5. Exemplo de uso (python)
6. Notas de complexidade

Formato: Markdown puro."""

    resposta, ok = chat_with_ollama([
        {"role": "system", "content": "Voce e um gerador de documentacao tecnica preciso e direto."},
        {"role": "user", "content": prompt},
    ], temperature=0.3, max_tokens=2500)
    return resposta if ok else f"Erro: {resposta}"


def document_project(project_path: Path, output_dir: Path):
    """Documenta um projeto Python inteiro: analisa + gera Markdown por arquivo."""
    analyzer = CodeAnalyzer(project_path)
    files = analyzer.scan()
    output_dir.mkdir(parents=True, exist_ok=True)

    index = [f"# Documentacao do Projeto\n\nGerado em: **{os.getenv('TZ','UTC')}**\n\n", "## Arquivos\n"]

    for f in files:
        analysis = analyzer.parse(f)
        if "erro" in analysis:
            continue
        doc = generate_doc_for_file(analysis)

        out_name = f"{f.stem}.md"
        out_path = output_dir / out_name
        out_path.write_text(doc, encoding="utf-8")

        index.append(f"- [{f.name}]({out_name}) — {len(analysis['funcs'])} funcs, {len(analysis['classes'])} classes, complex. {analysis['complexity']}")
        print(f"  ✓ {f.name} → {out_name}")

    (output_dir / "index.md").write_text("\n".join(index), encoding="utf-8")
    print(f"\n[OK] Documentacao gerada em: {output_dir}/")


def chat_with_project(project_path: Path, question: str):
    """Carrega contexto do projeto e responde perguntas sobre o código."""
    analyzer = CodeAnalyzer(project_path)
    files = analyzer.scan()
    context = []
    for f in files:
        analysis = analyzer.parse(f)
        if "erro" not in analysis:
            context.append(f"Arquivo: {analysis['path']}\nFuncoes: {[fn['name'] for fn in analysis['funcs']]}\nClasses: {[c['name'] for c in analysis['classes']]}\n")

    context_str = "\n".join(context[:20])  # limita a 20 arquivos para performance
    resposta, ok = chat_with_ollama([
        {"role": "system", "content": f"Voce e um assistente tecnico que conhece este projeto:\n{context_str}"},
        {"role": "user", "content": question},
    ], temperature=0.4, max_tokens=2000)
    print(resposta if ok else f"Erro: {resposta}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Auto-Documenter via IA Local")
    parser.add_argument("--scan", metavar="DIR", help="Escanear e documentar projeto")
    parser.add_argument("--output", metavar="DIR", default="./docs", help="Pasta de saida")
    parser.add_argument("--chat", metavar="PERGUNTA", help="Fazer pergunta sobre o projeto")
    args = parser.parse_args()

    if args.scan:
        document_project(Path(args.scan), Path(args.output))
    elif args.chat:
        document_project(Path(args.chat), Path(args.output))  # indireto, nao usado
    else:
        # Demo
        print("[DEMO] Analisando pasta atual:")
        document_project(Path("."), Path("./docs"))
