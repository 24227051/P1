import app as subject
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("RA_ALUNO", "123456")
    flask_app = subject.create_app({
        "TESTING": True,
        "OLLAMA_URL": "http://ollama",
        "MODELO": "modelo-teste",
    })
    return flask_app.test_client()


def test_consultar_boletim_retorna_erro_para_ra_inexistente():
    resultado = subject.consultar_boletim("000000")

    assert '"erro"' in resultado
    assert "000000" in resultado


def test_processar_atendimento_retorna_resposta_do_modelo():
    resposta = MagicMock()
    resposta.message.tool_calls = []
    resposta.message.content = "Resposta simulada"

    with patch("app.Client") as mock_client_class:
        mock_client_class.return_value.chat.return_value = resposta

        resultado, acoes = subject.processar_atendimento(
            ra="123456",
            texto_usuario="Qual é minha dúvida?",
            ollama_url="http://ollama",
            modelo="modelo-teste",
        )

    assert resultado == "Resposta simulada"
    assert acoes == []
    mock_client_class.assert_called_once()
    mock_client_class.return_value.chat.assert_called_once()


def test_processar_atendimento_exige_url():
    with pytest.raises(ValueError, match="OLLAMA_URL"):
        subject.processar_atendimento(
            ra="123456",
            texto_usuario="Olá",
            ollama_url="",
            modelo="modelo-teste",
        )


def test_post_perguntar_exibe_resposta(client):
    with patch(
        "app.processar_atendimento",
        return_value=("Resposta simulada", []),
    ) as mock_processar:
        resposta = client.post(
            "/perguntar",
            data={"texto_resumo": "Minha pergunta"},
        )

    assert resposta.status_code == 200
    assert b"Resposta simulada" in resposta.data
    mock_processar.assert_called_once()


def test_post_perguntar_rejeita_ra_ausente(client, monkeypatch):
    monkeypatch.delenv("RA_ALUNO")

    resposta = client.post(
        "/perguntar",
        data={"texto_resumo": "Minha pergunta"},
    )

    assert resposta.status_code == 400
    assert resposta.json == {"erro": "O RA do aluno é obrigatório"}


@pytest.mark.parametrize(
    ("texto", "limite", "status"),
    [
        ("   ", 1000, 400),
        ("texto longo", 3, 413),
    ],
)
def test_post_perguntar_valida_texto(client, texto, limite, status):
    client.application.config["MAX_INPUT_CHARS"] = limite

    resposta = client.post(
        "/perguntar",
        data={"texto_resumo": texto},
    )

    assert resposta.status_code == status