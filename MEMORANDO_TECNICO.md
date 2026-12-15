# Memorando técnico

## Resumo executivo

A recomendação é utilizar IA em classificar mensagens por assunto e enviar automaticamente respostas consideradas simples.

O encaminhamento da mensagem ao setor responsável não requer uma solução baseada em IA, pois trata-se de um roteamento lógico. Na solução proposta o encaminhamento de mensagens é feito pela IA apenas pela facilidade.

Deverá ser exigido revisão humana em produzir um rascunho de resposta.

Não implementar nas condições atuais a identificação da prioridade da solicitação e a decisão sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas.

Um piloto em ambiente seguro (usuário logado) poderá ser utilizado seguindo as regras definidas abaixo.

## Análise das funcionalidades

objetivo;
entrada;
resultado esperado;
possível uso de IA;
alternativa mais simples;
principais riscos;
recomendação.



## Funcionamento e limitações dos LLMs
Explique, de forma acessível, quais características dos modelos afetam o caso.

Relacione os conceitos aos resultados observados nos testes.

## Prompts protótipos
Apresente entre dois e três prompts, explicando:

objetivo;
estrutura;
alteração entre versões;
resultado observado;
limitação remanescente.

## Critérios e casos de teste
Apresente os critérios definidos e uma tabela como:

| Caso | Entrada ou situação | Resultado esperado | Resultado obtido | Avaliação |
| :--- | :--- | :--- | :--- | :--- |


## Riscos e mitigações
Apresente os principais riscos éticos, legais e operacionais.

Para cada risco, informe:

funcionalidade afetada;
possível impacto;
medida de mitigação;
responsabilidade humana necessária.

## Recomendação por funcionalidade
Classifique cada funcionalidade como:

usar IA;
usar IA com revisão humana;
usar solução não baseada em IA;
não implementar nas condições atuais.

| Funcionalidade | Classificação |
| :--- | :--- |
| classificar mensagens por assunto | usar IA |
| identificar a prioridade da solicitação | não implementar nas condições atuais |
| encaminhar a mensagem ao setor responsável | usar solução não baseada em IA |
| produzir um rascunho de resposta | usar IA com revisão humana |
| enviar automaticamente respostas consideradas simples | usar IA |
| apoiar decisões sobre revisão de nota, concessão de benefício financeiro ou aplicação de medidas acadêmicas | não implementar nas condições atuais |

## Recomendação sobre piloto

O piloto poderá ser realizado utilizando a classificação das mensagem pelos seguintes setores: Secretaria, Financeiro, Pedagógico, Suporte (TI) e Atendimento. A mensagem deverá ser enviada em ambiente seguro. Será enviado para a LLM avaliar o RA do aluno logado e a mensagem. A IA deverá classificar a mensagem por assunto. As mensagens correpondentes ao setores Financeiro, Pedagógico e Suporte (TI) deverão ser encaminhadas ao setor responsável. O encaminhamento deverá ser realizado pela chamada de função (Tool Calling) do modelo de IA. Caso a IA não consiga identificar o setor deverá encaminhar para o Atendimento. Caso a mensagem seja da Secretaria a IA poderá responder caso esteja definido no contexto ou chamar uma função de boletim e envio para o setor. O histórico das chamadas de ferramenta e abertura de protocolo para o aluno devem ser previstos. 

## Evolução por nível
Resuma:

o que foi produzido no Básico;
o que foi acrescentado no Intermediário;
o que foi consolidado no Avançado.

## Uso de IA no desenvolvimento
Registre apenas as interações que influenciaram significativamente o trabalho.

Informe:

ferramenta utilizada;
tarefa delegada;
resultado aproveitado;
correções ou adaptações realizadas;
forma de verificação.
Não é necessário reproduzir conversas completas.

## Reflexão final
Explique brevemente:

principal aprendizado;
maior dificuldade;
aspecto que ainda precisa ser aprimorado.