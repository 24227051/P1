# P1 — Atendimento Educacional com LLM

## Resumo do Caso

Uma instituição de ensino digital recebe milhares de mensagens mensais de estudantes que tratam de temas como:
- matrícula;
- documentos;
- pagamentos;
- calendário acadêmico;
- revisão de notas;
- acesso ao ambiente virtual;
- solicitações administrativas.

Atualmente, a equipe de atendimento lê as mensagens, identifica o assunto, encaminha cada solicitação para o setor responsável e, em alguns casos, prepara uma resposta inicial.

Para reduzir o tempo de atendimento, a instituição está considerando utilizar inteligência artificial nas seguintes atividades:

- classificar mensagens por assunto;
- identificar a prioridade da solicitação;
- encaminhar a mensagem ao setor responsável;
- produzir um rascunho de resposta;
- enviar automaticamente respostas consideradas simples;
- apoiar decisões sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas.

As mensagens podem conter:

- dados pessoais;
- informações financeiras;
- notas;
- documentos;
- informações relacionadas à vida acadêmica dos estudantes.

A direção da instituição solicitou uma análise técnica antes de autorizar qualquer desenvolvimento. A pergunta motriz é: esse problema deveria realmente ser resolvido com inteligência artificial?

## Objetivo do Projeto


## Estrutura dos Arquivos


## Ferramentas Utilizadas

Aplicação web desenvolvida em Python e Flask para enviar textos a um servidor interno do Ollama e exibir o resumo gerado pelo modelo `qwen3.5:9b-q4_K_M`. Nesse projeto P1 foi utlizado o recurso de Tool Calling (chamada de ferramentas).


## Instruções para reproduzir os Testes


## Link para o Memorando

[Ver Memorando Técnico](./MEMORANDO_TECNICO.md)

## Link para o Vídeo
[Assista ao vídeo de demonstração](https://youtube.com)

## Identificação do Autor
Fabio Luiz Paranhos Borelli

## Implantação e Execução no Devel LLM Portal

### 1. Clonar o repositório

```bash
git clone https://github.com/24227051/P1.git
```

### 2. Criar e ativar o ambiente virtual

No Windows:

```powershell
python -m venv venv
.\venv\Scripts\activate
```

No Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Criar container

- Criar a imagem

```powershell
docker build -t p1-atendimento:1.0 .
```

- Para gerar um arquivo da imagem:

```powershell
docker save -o p1-atendimento.tar p1-atendimento:1.0
```

### 5. Implantar

Acesse o ambiente de institucional:

- Clique em: Enviar container

- Preencha a Porta do container
```env
8080
```

- Preencha as Variáveis de ambiente
```env
OLLAMA_URL=https://llm-internal.softex:9001
MODELO=qwen3.5:9b-q4_K_M
RA_ALUNO=123456
```

- Em Arquivo .tar da Imagem Docker, Clique em Escolher Arquivo
e selecione o arquivo .tar gerado anteriormente

- Clique em: Enviar

### 6. Iniciar a aplicação

- Clique em: Iniciar
- Clique em: Abrir 8080/tcp
- Digite o texto no formulário e clique em **Enviar Atendimento**.

## 7. Configuração dos testes unitários
- Instalar as dependências de teste (e cobertura de código):
```bash
pip install pytest pytest-cov
```

## 8. Execução dos testes
- Executar os testes no terminal
```bash
pytest -v
```
ou para cobertura:
```bash
pytest --cov=app
```