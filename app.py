import os
import httpx
from flask import Flask, jsonify, render_template_string, request
from ollama import Client, ResponseError

HTML_INDEX = """
<!DOCTYPE html>
<html>
<head>
    <title>Interface LLM - P1 - Envio de Mensagens</title>
    <meta charset="utf-8">
</head>
<body style="font-family: Arial, sans-serif; margin: 40px; background-color: #f4f4f9;">
    <h2>Incluir Mensagem (limite 1000 caracteres)</h2>
    <form action="/perguntar" method="POST" style="margin-bottom: 20px;">
        <textarea name="texto_resumo" rows="5" cols="60" maxlength="1000" placeholder="Digite sua mensagem aqui..." required></textarea><br><br>
        <button type="submit" style="padding: 10px 20px; cursor: pointer;">Enviar para LLM</button>
    </form>
</body>
</html>
"""

HTML_RESULTADO = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>Interface LLM - P1 - Envio de Mensagens</title>
</head>
<body style="font-family: Arial; margin: 40px;">
    <h2>Análise da Mensagem</h2>
    <p><strong>Mensagem enviada:</strong></p>
    <p>{{ user_input }}</p>

    <p><strong>Resposta da LLM:</strong></p>
    <div style="white-space: pre-wrap;">{{ resposta }}</div>

    <br>
    <a href="/">Enviar outra mensagem</a>
</body>
</html>
"""

PROMPT_SISTEMA = """Você é um assistente especialista em triagem e roteamento de atendimento educacional. Sua única tarefa é ler a mensagem de um aluno e classificá-la em exatamente UMA das categorias abaixo.

### CATEGORIAS PERMITIDAS:
1. SECRETARIA: Matrícula, rematrícula, trancamento, emissão de documentos (histórico, declaração, diploma), calendário acadêmico, prazos administrativos e alteração de dados cadastrais.
2. FINANCEIRO: Pagamentos, segunda via de boletos, mensalidades, descontos, bolsas, reembolsos, cobranças e negociação de dívidas.
3. PEDAGOGICO: Revisão de notas, faltas, conteúdo das aulas, material didático, atividades, provas, TCC/estágio e dúvidas direcionadas a professores ou tutores.
4. SUPORTE_TI: Dificuldades de login, recuperação de senha, acesso ao Ambiente Virtual de Aprendizagem (AVA), travamentos, links quebrados e erros técnicos na plataforma.
5. ATENDIMENTO: Saudações genéricas ("Oi", "Bom dia"), dúvidas gerais sobre cursos que não se encaixam acima ou mensagens ambíguas/incompreensíveis.

### REGRAS DE CLASSIFICAÇÃO:
- Analise a intenção principal da mensagem.
- Se a mensagem mencionar mais de um assunto (ex: "não consigo baixar o boleto porque o sistema deu erro"), priorize a causa raiz (neste caso, SUPORTE_TI) ou o pedido mais crítico.
- NÃO responda à dúvida do aluno.
- NÃO adicione explicações, saudações ou texto extra.
- Retorne APENAS o nome exato da categoria em letras maiúsculas, conforme listado acima.

### EXEMPLOS:
Mensagem: "Bom dia, preciso da minha declaração de matrícula para o estágio."
Classificação: SECRETARIA

Mensagem: "Meu boleto venceu ontem, consigo gerar outro sem juros?"
Classificação: FINANCEIRO

Mensagem: "O professor ainda não lançou a nota da minha prova substitutiva."
Classificação: PEDAGOGICO

Mensagem: "Coloco meu CPF e senha no portal mas a tela fica toda branca."
Classificação: SUPORTE_TI

Mensagem: "Olá, tudo bem? Gostaria de tirar uma dúvida."
Classificação: ATENDIMENTO"""


def gerar_resumo(texto_usuario: str, ollama_url: str, modelo: str, verify_ssl: bool = False) -> tuple[list[dict], str]:
    """Monta as mensagens e realiza a chamada usando ollama.chat."""
    if not ollama_url:
        raise ValueError("A variável de ambiente OLLAMA_URL não está configurada.")

    # Instancia o cliente apontando para a URL base e configurando SSL/Timeout (via httpx)
    client = Client(
        host=ollama_url,
        verify=verify_ssl,
        timeout=httpx.Timeout(600.0, connect=5.0),
    )

    mensagens = [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": texto_usuario},
    ]

    resposta = client.chat(
        model=modelo,
        messages=mensagens,
        think=False,
        stream=False,
    )

    resultado = resposta.get("message", {}).get("content", "Sem resposta da LLM.")
    return mensagens, resultado


def create_app(test_config: dict | None = None) -> Flask:
    """Application Factory do Flask."""
    app = Flask(__name__)

    ollama_url = os.getenv("OLLAMA_URL")

    app.config.from_mapping(
        # O Client do Ollama já adiciona /api/chat automaticamente, então usamos apenas a URL base
        OLLAMA_URL=ollama_url.rstrip("/") if ollama_url else None,
        MODELO=os.getenv("MODELO"),
        MAX_INPUT_CHARS=1_000,
        VERIFY_SSL=False,
    )

    if test_config:
        app.config.update(test_config)

    @app.route("/", methods=["GET"])
    def pagina_inicial():
        return render_template_string(HTML_INDEX)

    @app.route("/perguntar", methods=["POST"])
    def perguntar_llm():
        max_chars = app.config["MAX_INPUT_CHARS"]
        user_input = (request.form.get("texto_resumo") or "").strip()

        if not user_input:
            return jsonify({"erro": "O texto não pode estar vazio"}), 400

        if len(user_input) > max_chars:
            return jsonify({"erro": f"O texto excede o limite de {max_chars} caracteres"}), 413

        try:
            mensagens, resultado = gerar_resumo(
                texto_usuario=user_input,
                ollama_url=app.config["OLLAMA_URL"],
                modelo=app.config["MODELO"],
                verify_ssl=app.config["VERIFY_SSL"],
            )
            return render_template_string(HTML_RESULTADO, prompt=mensagens, user_input=user_input, resposta=resultado)

        except httpx.TimeoutException:
            return jsonify({"erro": "Timeout ao conectar ou aguardar a LLM"}), 504
        except httpx.ConnectError as err:
            # Erros de SSL ou conexão recusada no httpx caem aqui
            if "SSL" in str(err).upper():
                return (
                    jsonify(
                        {
                            "erro": "Falha na verificação do certificado SSL da LLM.",
                            "detalhes": str(err),
                            "ajuda": "Verifique os certificados CA ou a data/hora do servidor conforme o FAQ do manual.",
                        }
                    ),
                    500,
                )
            return jsonify({"erro": "LLM inacessível", "detalhes": str(err)}), 502
        except ResponseError as resp_err:
            return jsonify({"erro": "Erro retornado pela API do Ollama", "detalhes": resp_err.error}), resp_err.status_code
        except Exception as e:
            return jsonify({"erro": "Erro ao conectar na LLM interna", "detalhes": str(e)}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8080)