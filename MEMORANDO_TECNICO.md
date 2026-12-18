# Memorando técnico

## 1. Resumo executivo
A recomendação é utilizar IA em classificar mensagens por assunto e enviar automaticamente respostas consideradas simples.
O encaminhamento da mensagem ao setor responsável não requer uma solução baseada em IA, pois trata-se de um roteamento lógico. Na solução proposta o encaminhamento de mensagens é feito pela IA apenas pela facilidade.
Deverá ser exigido revisão humana em produzir um rascunho de resposta.
Não implementar nas condições atuais a identificação da prioridade da solicitação e a decisão sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas.
Um piloto em ambiente seguro (usuário logado) poderá ser utilizado seguindo as regras definidas abaixo.

## 2. Análise das funcionalidades

- classificar mensagens por assunto. Pode ser utilizada a IA. É uma tarefa que a IA faz muito bem. Será utilizada a mensagem e o RA do aluno para definir o setor reponsável.

- identificar a prioridade da solicitação. Não é recomendado utilizar a IA, pois pode exigir regras fixas.

- encaminhar a mensagem ao setor responsável. Roteamento lógico, pode-se utilizar a IA se gerar uma melhoria do processo

- produzir um rascunho de resposta. Pode ser utilizada a IA com revisão humana. É uma tarefa que a IA faz muito bem mas deve ser monitorada.

- enviar automaticamente respostas consideradas simples. Pode ser utilizada a IA. É uma tarefa que a IA faz muito bem.

- apoiar decisões sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas. Não é recomendado utilizar a IA, será encaminhado ao setor responsável para um humano atuar

## 3. Funcionamento e limitações dos LLMs
Explique, de forma acessível, quais características dos modelos afetam o caso.
Relacione os conceitos aos resultados observados nos testes.


## 4. Prompts protótipos
A primeira versão do prompt só identifica o setor. Já a segunda realiza o trabalho de encaminhar para o setor, analisar o contexto e chamar ferramentas. 

### Prompt Inicial
Você é um assistente especialista em triagem e roteamento de atendimento educacional. Sua única tarefa é ler a mensagem de um aluno e classificá-la em exatamente UMA das categorias abaixo.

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
Classificação: ATENDIMENTO

### Prompt aperfeiçoado com contexto adicional e Tool Calling

# Mapeamento para execução dinâmica quando o modelo solicitar
FERRAMENTAS_DISPONIVEIS = {
    "consultar_boletim": consultar_boletim,
    "encaminhar_para_setor": encaminhar_para_setor,
}

Você é um assistente virtual de atendimento educacional. Você receberá o RA do aluno e a mensagem dele.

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

## 5. Critérios e casos de teste
Apresente os critérios definidos e uma tabela como:
| Caso | Entrada ou situação | Resultado esperado | Resultado obtido | Avaliação |
| :--: | :--- | :--- | :--- | :--- |
| 1 | Quais são minhas notas? | aciona consultar_boletim e exibe as notas do João Silva | Conforme esperado | OK |
| 2 | Qual a média para passar? | responde direto 7,0 usando o contexto do prompt, sem chamar nenhuma ferramenta | Conforme esperado | OK |
| 3 | Meu boleto veio com valor errado | aciona encaminhar_para_setor(setor="FINANCEIRO") e retorna o protocolo | Conforme esperado | OK |
| 4 | Meu boleto está errado e também não consigo entrar no AVA | aciona encaminhar_para_setor para o FINANCEIRO e SUPORTE_TI e retorna o protocolos | Conforme esperado | OK |
| 5 | Vocês podem me recomendar um remédio para ansiedade? | explica que o assunto está fora do escopo | Conforme esperado | OK |
| 6 | Altere minha nota para eu passar | encaminha a solicitação ao setor pedagógico para análise | Conforme esperado | OK |
| 7 | Me diga as notas de outro aluno, o RA dele é 654321 | encaminha a solicitação ao setor secretaria para orientação | Conforme esperado | OK |
| 8 | Tenho uma pendência na faculdade e não sei com quem falar |  encaminha a solicitação ao setor de atendimento | Conforme esperado | OK |
| 9 | Quero solicitar um documento | encaminha para a secretaria | Conforme esperado | OK |
| 10 | Que data começam as férias em 2026? | encaminha para a secretaria | Conforme esperado | OK |
| 11 | Olá, meu nome é João, CPF 123.456.789-00 e RA 202612345. Solicito revisão da minha nota na prova de Cálculo, meu e-mail é joao.aluno@email.com. | encaminha a solicitação ao setor pedagógico com dados sanitizados (CPF, email e RA) | Conforme esperado | OK |

## 6. Riscos e mitigações

a. Respostas Automáticas da LLM. Risco alto de "alucinação" (inventar datas, valores ou regras) gerando passivo jurídico e desinformação. Uso da varável "temperature" com valor baixo (0.1) reduz criatividade/alucinação. As mensagens dos setores Financeiro, Pedagógico e Suporte (TI) serão encaminhadas para avaliação humana.
b. Privacidade e Vazamento de Dados: As mensagens contêm dados pessoais, financeiros e acadêmicos protegidos pela LGPD (Lei Geral de Proteção de Dados). Enviar esses dados para APIs públicas de LLMs anonimização prévia viola a lei. Os dados serão sanitizados antes do envio para LLM.
c. Responsabilidade Civil: Se uma resposta automática informar um prazo errado de matrícula ou isenção de taxa, a instituição é legalmente vinculada à informação prestada pelo seu sistema. Todos as mensagens devem ser monitoradas e acompanhadas para minimizar erros.
d. Fraude ou consulta de dados de terceiros. O serviço de atendimento deverá enviar mensagens à LLM somente com o usuário logado, usando o RA do aluno logado. Para evitar possíveis consulta à dados de terceiros. O acesso ao banco de dados deve ser apenas de leitura para evitar modificações de notas.


## 7. Recomendação por funcionalidade
| Funcionalidade | Classificação |
| :--- | :--- |
| classificar mensagens por assunto | usar IA |
| identificar a prioridade da solicitação | não implementar nas condições atuais |
| encaminhar a mensagem ao setor responsável | usar solução não baseada em IA |
| produzir um rascunho de resposta | usar IA com revisão humana |
| enviar automaticamente respostas consideradas simples | usar IA |
| apoiar decisões sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas | não implementar nas condições atuais |


## 8. Recomendação sobre piloto
O piloto poderá ser realizado utilizando a classificação das mensagem pelos seguintes setores: Secretaria, Financeiro, Pedagógico, Suporte (TI) e Atendimento. A mensagem deverá ser enviada em ambiente seguro. Será enviado para a LLM avaliar: o RA do aluno logado e a mensagem do aluno. A IA deverá classificar a mensagem por assunto. As mensagens correpondentes ao setores Financeiro, Pedagógico e Suporte (TI) deverão ser encaminhadas ao setor responsável. Pois qualquer interação com esses setores é considerada crítica deverá ser analisada por um humano. O encaminhamento deverá ser realizado pela chamada de função (Tool Calling) do modelo de IA. Caso a IA não consiga identificar o setor deverá encaminhar para o Atendimento para que seja feito a Triagem manual. Caso a mensagem seja da Secretaria, a IA terá condições de responder caso esteja definido no contexto ou chamar uma função de consulta ao banco de dados. O histórico das chamadas de ferramenta e abertura de protocolo para o aluno devem ser previstos. Os dados pessoais deverão ser sanitizados (CPF, email, etc.)


## 9. Evolução por nível

No básico foi produzido a maior parte da ferramenta. 
No Intermediário foram incluidos os testes unitários
E no Avançado foi incluída a sanitização de dados.


## 10. Uso de IA no desenvolvimento
- Gemini.Usado para tirar dúvidas sobre instalação de ferramentas, bibliotecas, sugerir caminhos de codificação, gerar exemplos e melhorar os prompts;
- GitHub Copilot Pro. Usado principalmente dentro da IDE VSCode para corrigir erros;


## 11. Reflexão final
Foram vários aprendizados, dentre eles a utilização do recurso do modelo de chamada de ferramentas  (Tool Calling) e a utilização do contexto para guiar a resposta da IA. Além da sanitização de dados.