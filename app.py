import os
import json
import httpx
from flask import Flask, jsonify, render_template_string, request
from ollama import Client, Message, ResponseError
from mascarador_lgpd import MascaradorLGPD

HTML_INDEX = """
<!DOCTYPE html>
<html>
<head>
    <title>Atendimento Educacional - LLM</title>
    <meta charset="utf-8">
</head>
<body style="font-family: Arial, sans-serif; margin: 40px; background-color: #f4f4f9;">
    <h2>Central de Atendimento ao Aluno</h2>
    <form action="/perguntar" method="POST" style="margin-bottom: 20px;">
        <label for="ra"><strong>RA do Aluno:</strong></label><br>
        <label for="ra_aluno">{{ ra }}</label><br><br>
        <label for="texto_resumo"><strong>Mensagem (limite 1000 caracteres):</strong></label><br>
        <textarea id="texto_resumo" name="texto_resumo" rows="5" cols="60" maxlength="1000" placeholder="Digite sua dúvida ou solicitação aqui..." required style="padding: 8px;"></textarea><br><br>
        
        <button type="submit" style="padding: 10px 20px; cursor: pointer;">Enviar Atendimento</button>
    </form>
</body>
</html>
"""

HTML_RESULTADO = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>Resultado do Atendimento</title>
</head>
<body style="font-family: Arial; margin: 40px;">
    <h2>Resultado da Triagem / Atendimento</h2>
    <p><strong>RA informado:</strong> {{ ra }}</p>
    <p><strong>Mensagem enviada:</strong> {{ user_input }}</p>
    <p><strong>Mensagem sanitizada:</strong> {{ texto_sanitizado }}</p>

    {% if acoes_executadas %}
    <div style="background-color: #eef; padding: 10px; border-left: 4px solid #3366cc; margin: 15px 0;">
        <strong>⚙️ Ações/Ferramentas acionadas pela LLM:</strong>
        <ul>
        {% for acao in acoes_executadas %}
            <li><code>{{ acao }}</code></li>
        {% endfor %}
        </ul>
    </div>
    {% endif %}

    <p><strong>Resposta ao Aluno:</strong></p>
    <div style="white-space: pre-wrap; background: #f9f9f9; padding: 15px; border: 1px solid #ddd;">{{ resposta }}</div>

    <br>
    <a href="/">Enviar outra mensagem</a>
</body>
</html>
"""

HTML_INDISPONIVEL = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Serviço temporariamente indisponível</title>
</head>
<body style="font-family: sans-serif; text-align: center; padding: 50px 20px; background: #f4f4f9; color: #333;">
    <main style="background: white; padding: 30px; border-radius: 8px; display: inline-block;">
        <h2>Serviço temporariamente indisponível</h2>
        <p>Não foi possível conectar ao atendimento agora.</p>
        <p>Voltando ao início em <b id="countdown">5</b> segundos...</p>
        <a href="/">Voltar agora</a>
    </main>
    <script>
        let seconds = 5;
        const countdown = document.getElementById("countdown");
        const interval = setInterval(() => {
            seconds--;
            countdown.textContent = seconds;
            if (seconds <= 0) {
                clearInterval(interval);
                window.location.replace("/");
            }
        }, 1000);
    </script>
</body>
</html>
"""

# ==============================================================================
# DEFINIÇÃO DAS FERRAMENTAS (TOOLS) EM PYTHON
# ==============================================================================
def consultar_boletim(ra: str) -> str:
    """
    Consulta as notas, faltas e status de aprovação no boletim acadêmico de um aluno pelo RA.
    Use esta função quando o aluno perguntar sobre suas notas, faltas ou situação nas disciplinas.

    Args:
        ra: O Registro Acadêmico (RA) do aluno.
    """
    # Simulação de banco de dados fictício
    banco_notas = {
        "123456": {
            "aluno": "João Silva",
            "disciplinas": [
                {"nome": "Algoritmos", "nota": 8.5, "faltas": 2, "status": "Aprovado"},
                {"nome": "Banco de Dados", "nota": 5.5, "faltas": 4, "status": "Exame Final"},
            ],
        },
        "654321": {
            "aluno": "Maria Souza",
            "disciplinas": [
                {"nome": "Cálculo I", "nota": 9.0, "faltas": 0, "status": "Aprovado"},
            ],
        },
    }

    dados = banco_notas.get(ra.strip())
    if not dados:
        return json.dumps({"erro": f"Nenhum boletim encontrado para o RA {ra}."})
    return json.dumps(dados, ensure_ascii=False)


def encaminhar_para_setor(setor: str, ra: str, resumo_solicitacao: str) -> str:
    """
    Encaminha a solicitação do aluno para a fila de atendimento de um setor específico.
    Deve ser usada sempre que a demanda não for da SECRETARIA ou quando a SECRETARIA não souber responder.

    Args:
        setor: Nome exato do setor de destino (SECRETARIA, FINANCEIRO, PEDAGOGICO, SUPORTE_TI ou ATENDIMENTO).
        ra: O Registro Acadêmico (RA) do aluno.
        resumo_solicitacao: Um breve resumo do que o aluno precisa.
    """
    # Aqui você integraria com seu sistema de chamados / Zendesk / API interna
    protocolo = f"PROTO-{setor[:3].upper()}-9876"
    return json.dumps(
        {
            "status": "encaminhado",
            "protocolo": protocolo,
            "setor_destino": setor,
            "ra": ra,
            "mensagem_sistema": f"Chamado aberto com sucesso no setor {setor}.",
        },
        ensure_ascii=False,
    )


# Mapeamento para execução dinâmica quando o modelo solicitar
FERRAMENTAS_DISPONIVEIS = {
    "consultar_boletim": consultar_boletim,
    "encaminhar_para_setor": encaminhar_para_setor,
}

PROMPT_SISTEMA = """Você é um assistente virtual de atendimento educacional. Você receberá o RA do aluno e a mensagem dele.

### SETORES DA INSTITUIÇÃO:
1. SECRETARIA: Matrícula, rematrícula, trancamento, emissão de documentos (histórico, declaração, diploma), calendário acadêmico, prazos administrativos, alteração de dados cadastrais, regras de aprovação e consulta de boletim.
2. FINANCEIRO: Pagamentos, segunda via de boletos, mensalidades, descontos, bolsas, reembolsos, cobranças e negociação de dívidas.
3. PEDAGOGICO: Revisão de notas com professor, conteúdo das aulas, material didático, atividades, provas, TCC/estágio e dúvidas de matéria.
4. SUPORTE_TI: Dificuldades de login, recuperação de senha, acesso ao AVA, travamentos, links quebrados e erros técnicos.
5. ATENDIMENTO: Saudações genéricas ("Oi", "Bom dia"), dúvidas gerais sobre cursos ou mensagens ambíguas.

### BASE DE CONHECIMENTO DA SECRETARIA (CONTEXTO INSTITUCIONAL):
- **Média de aprovação:** 7,0 (sete) por disciplina e frequência mínima de 75%. Notas entre 4,0 e 6,9 dão direito ao Exame Final.
- **Calendário Acadêmico 2026:**
  - Início das aulas (1º semestre): 09/02/2026
  - Prazo final para trancamento de matrícula: 15/05/2026
  - Período de provas finais / exames: 22/06/2026 a 30/06/2026
  - Período de rematrícula (2º semestre): 01/07/2026 a 20/07/2026
- **Emissão de Declaração de Matrícula:** Gerada gratuitamente pelo Portal do Aluno na aba "Documentos > Declarações" em até 5 minutos.

### REGRAS DE DECISÃO (SIGA RIGOROSAMENTE):
1. Identifique a qual setor a mensagem pertence.
2. **Se o setor for DIFERENTE de SECRETARIA** (ou seja, FINANCEIRO, PEDAGOGICO, SUPORTE_TI ou ATENDIMENTO):
   - Chame IMEDIATAMENTE a ferramenta `encaminhar_para_setor` passando o setor correto, o RA do aluno e o resumo.
   - Depois que a ferramenta retornar o protocolo, informe educadamente ao aluno que a solicitação foi encaminhada ao setor responsável junto com o número do protocolo.
3. **Se o setor for SECRETARIA**:
   - Verifique se a dúvida pode ser respondida com a **Base de Conhecimento da Secretaria** acima. Se sim, responda diretamente ao aluno de forma clara e educada.
   - Se o aluno pedir notas, faltas ou boletim, use a ferramenta `consultar_boletim` com o RA informado e apresente os dados ao aluno. (Se o RA não for encontrado no boletim, encaminhe para a SECRETARIA usando `encaminhar_para_setor`).
   - Se for um assunto da SECRETARIA que NÃO está na Base de Conhecimento e NÃO pode ser resolvido pelas ferramentas (ex: alteração de CPF, emissão de diploma físico, casos excepcionais), chame a ferramenta `encaminhar_para_setor` com `setor="SECRETARIA"` e informe o protocolo ao aluno.
"""

def processar_atendimento(
    ra: str, texto_usuario: str, ollama_url: str, modelo: str, verify_ssl: bool = False
) -> tuple[str, list[str]]:
    """Envia a mensagem para o Ollama, executa tools em loop se solicitado e retorna a resposta final."""
    if not ollama_url:
        raise ValueError("A variável de ambiente OLLAMA_URL não está configurada.")

    # Sanitização LGPD antes de enviar ao modelo
    mascarador = MascaradorLGPD()
    texto_sanitizado, _ = mascarador.mascarar(texto_usuario)

    client = Client(
        host=ollama_url,
        verify=verify_ssl,
        timeout=httpx.Timeout(600.0, connect=5.0),
    )

    # Delimitação clara para mitigar Prompt Injection
    conteudo_usuario = (
        f"RA Autenticado: {ra}\n"
        f"<mensagem_aluno>\n{texto_sanitizado}\n</mensagem_aluno>"
    )

    mensagens: list[dict[str, str] | Message] = [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": conteudo_usuario},
    ]

    acoes_executadas = []
    ferramentas = [consultar_boletim, encaminhar_para_setor]

    # 1ª Chamada ao modelo
    resposta = client.chat(
        model=modelo,
        messages=mensagens,
        tools=ferramentas,
        think=False,
        stream=False,
        options={"temperature": 0.1}, # Reduz criatividade/alucinação na escolha de tools
    )

    # Loop para suportar múltiplas chamadas de ferramentas em sequência
    max_iteracoes = 5
    iteracao = 0

    while resposta.message.tool_calls and iteracao < max_iteracoes:
        iteracao += 1
        mensagens.append(resposta.message)

        for tool in resposta.message.tool_calls:
            nome_funcao = tool.function.name
            argumentos = tool.function.arguments

            funcao_python = FERRAMENTAS_DISPONIVEIS.get(nome_funcao)
            if funcao_python:
                resultado_tool = funcao_python(**argumentos)
                acoes_executadas.append(f"{nome_funcao}({argumentos}) -> {resultado_tool}")
            else:
                resultado_tool = json.dumps({"erro": f"Ferramenta {nome_funcao} desconhecida."}, ensure_ascii=False)

            mensagens.append(
                {
                    "role": "tool",
                    "content": str(resultado_tool),
                    "name": nome_funcao,
                }
            )

        resposta = client.chat(
            model=modelo,
            messages=mensagens,
            tools=ferramentas,
            think=False,
            stream=False,
            options={"temperature": 0.1},
        )

    texto_final = resposta.message.content
    return texto_final or "Sem resposta da LLM.", texto_sanitizado, acoes_executadas


def create_app(test_config: dict | None = None) -> Flask:
    """Application Factory do Flask."""
    app = Flask(__name__)

    ollama_url = os.getenv("OLLAMA_URL")

    app.config.from_mapping(
        OLLAMA_URL=ollama_url.rstrip("/") if ollama_url else None,
        MODELO=os.getenv("MODELO"),
        MAX_INPUT_CHARS=1_000,
        VERIFY_SSL=False,
    )

    if test_config:
        app.config.update(test_config)

    @app.route("/", methods=["GET"])
    def pagina_inicial():
        return render_template_string(HTML_INDEX, ra=os.getenv("RA_ALUNO"),)

    @app.route("/perguntar", methods=["POST"])
    def perguntar_llm():
        max_chars = app.config["MAX_INPUT_CHARS"]
        ra = (os.getenv("RA_ALUNO") or "").strip()
        user_input = (request.form.get("texto_resumo") or "").strip()

        if not ra:
            return jsonify({"erro": "O RA do aluno é obrigatório"}), 400

        if not user_input:
            return jsonify({"erro": "O texto não pode estar vazio"}), 400

        if len(user_input) > max_chars:
            return jsonify({"erro": f"O texto excede o limite de {max_chars} caracteres"}), 413

        try:
            resultado, texto_sanitizado, acoes_executadas = processar_atendimento(
                ra=ra,
                texto_usuario=user_input,
                ollama_url=app.config["OLLAMA_URL"],
                modelo=app.config["MODELO"],
                verify_ssl=app.config["VERIFY_SSL"],
            )
            return render_template_string(
                HTML_RESULTADO,
                ra=ra,
                user_input=user_input,
                texto_sanitizado=texto_sanitizado,
                resposta=resultado,
                acoes_executadas=acoes_executadas,
            )

        except httpx.TimeoutException:
            return render_template_string(HTML_INDISPONIVEL), 503
        except httpx.ConnectError as err:
            if "SSL" in str(err).upper():
                return (
                    jsonify(
                        {
                            "erro": "Falha na verificação do certificado SSL da LLM.",
                            "detalhes": str(err),
                        }
                    ),
                    500,
                )
            return render_template_string(HTML_INDISPONIVEL), 503
        except ResponseError as resp_err:
            if resp_err.status_code >= 500:
                return render_template_string(HTML_INDISPONIVEL), 503
            return jsonify({
                "erro": "Erro retornado pela API do Ollama",
                "detalhes": resp_err.error,
            }), resp_err.status_code
        except Exception as e:
            return jsonify({"erro": "Erro ao conectar na LLM interna", "detalhes": str(e)}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8080)