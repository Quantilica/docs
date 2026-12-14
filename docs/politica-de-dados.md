---
title: Política de dados, licenças e termos de uso
description: "Como a Quantilica trata dados públicos abertos: espelhamento fiel, LGPD, licença e redistribuição por fonte, uso responsável, citação e contato."
---

# Política de dados, licenças e termos de uso

A Quantilica é um conjunto de ferramentas que baixa dados públicos e abertos de fontes oficiais brasileiras, guarda cada arquivo com o seu manifesto de proveniência e o converte para Parquet. Esta página diz como o projeto trata esses dados e o que se espera de quem os usa. Ela descreve a prática do projeto; **não é aconselhamento jurídico** e não substitui os termos de cada fonte.

!!! warning "Os termos da fonte prevalecem"

    Cada órgão publica os seus dados sob a licença ou os termos de uso que escolheu (ou sem declarar nenhum). O código da Quantilica é MIT; os **dados** não são. Quem coleta e usa os dados é responsável por ler e respeitar os termos da fonte, inclusive ao armazenar, compartilhar ou publicar o que baixou.

## O que o projeto coleta {#o-que-coleta}

Os coletores acessam **exclusivamente dados públicos de fontes oficiais**, por requisições HTTP ou FTP padronizadas. A norma de desenvolvimento ([Fronteira de acesso e dados pessoais](normas/cli-fetchers/cenarios-e-casos.md#18-fronteira-de-acesso-e-dados-pessoais-em-fontes-públicas)) proíbe, em qualquer coletor, resolver ou contornar CAPTCHA, usar credenciais pessoais privadas e evadir bloqueios trocando de IP ou de proxy.

O que a fonte publica é o que o coletor guarda: cada arquivo baixado vem com um `.manifest.json` que registra a URL de origem, a data do download e o SHA-256 ([Proveniência & Manifestos](conceitos/proveniencia.md)). Os pacotes e esta documentação não distribuem as bases de dados: quem executa o coletor baixa da fonte para a sua própria máquina.

## Cópia fiel, sem mascarar colunas {#espelhamento-fiel}

O coletor e o conversor do lake **espelham a fonte como ela é publicada**. Não mascaram, não aplicam hash, não pseudonimizam e não descartam colunas do arquivo original; qualquer seleção de campos, anonimização ou controle de exibição pertence às camadas que vêm depois (a sua análise, a sua aplicação). A razão é que um espelhamento só serve de acervo e de prova se for íntegro: o hash do manifesto prova o que a fonte entregou, e o lake guarda o que o bruto continha.

Isso inclui **microdados com dados pessoais que o próprio órgão já publica**: nomes e identificadores parciais de sócios na base de CNPJ, candidaturas e doações eleitorais, administradores de fundos e titulares de processos administrativos e judiciais públicos. A [norma](normas/cli-fetchers/cenarios-e-casos.md#182-espelhamento-fiel-da-fonte-pública-sem-filtragem-no-coletor) cita esses casos. A página de dados de cada dataset traz o campo `dados_pessoais`, com as colunas e a categoria de cada uma, ou `nenhum` ([Documentação dos dados](normas/documentacao-dados.md)); as páginas da [Câmara](fontes/politica/camara-fetcher.md#dados-pessoais) e da [ANEEL](fontes/energia/aneel-fetcher.md#dados-pessoais) são exemplos.

!!! note "Dado público não é dado livre de regras"

    Um dado pessoal continua sendo dado pessoal quando é público. Se a sua análise trata dados de pessoas físicas, a Lei Geral de Proteção de Dados (Lei 13.709/2018, a LGPD) vale para **o tratamento que você faz**: avalie a finalidade, a necessidade e os direitos dos titulares, e evite reidentificar ou expor pessoas. Alguns órgãos tomam cuidados na publicação que você precisa respeitar: o INEP, por exemplo, ordena de propósito cada arquivo de microdados do ENADE por variáveis diferentes, e juntá-los por posição de linha fabrica registros que não existem (veja o [README do inep-fetcher](https://github.com/Quantilica/inep-fetcher#readme)).

## Licença e redistribuição de cada fonte {#licenca-e-redistribuicao}

Cada coletor declara os fatos da sua fonte num `FetcherInfo`, e esses fatos entram no [registro público de fetchers](https://index.quantilica.com/registry.json). Três campos importam aqui:

| Campo | Valores | O que significa |
|---|---|---|
| `licenca` | texto livre | A licença de uso dos dados **como a fonte a declara**, ou o registro de que a fonte não declara nenhuma. Exemplos que existem hoje: `Open Data Commons Open Database License (ODbL)`, `Creative Commons Atribuição (CC BY)`, `Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0)` e `Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016` |
| `redistribuicao` | `aberta`, `restrita` ou vazio | Aviso do projeto sobre redistribuir os dados. **Vazio quer dizer "ainda não avaliada": o projeto não a marca como restrita, mas também não a declarou liberada.** `restrita` marca a fonte cujos termos podem limitar a redistribuição (veja a próxima seção) |
| `restricao_nota` | texto livre | Motivo curto da marca de redistribuição, quando existe |

Três observações sobre a licença:

- **Cada licença tem condições próprias**: em geral, a CC BY pede atribuição, a ODbL pede atribuição e o compartilhamento de bases derivadas sob a mesma licença, e a CC BY-ND não admite obras derivadas. Leia o texto da licença da fonte; o registro só diz qual ela é.
- **"Sem licença declarada" não é uma licença.** Significa que a página da fonte não traz licença nem termos de uso. O registro anota a base legal sob a qual os dados são públicos (a Lei de Acesso à Informação, Lei 12.527/2011, e o Decreto 8.777/2016), e as páginas das fontes repetem isso (por exemplo, a do [INPE Queimadas](fontes/clima/inpe-fetcher.md#licença-dos-dados)). O que isso permite no seu caso concreto é uma leitura sua; em dúvida, pergunte ao órgão.
- **O registro é um ponto de partida.** Ele reflete o que o mantenedor encontrou na página da fonte na data da conferência. A fonte pode mudar os termos a qualquer momento, e quem vale é o texto vigente no site do órgão.

### Como consultar por fonte {#consultar-por-fonte}

- **Na página de dados do dataset**: a ficha técnica traz `Licença` e `Página oficial`. A página de cada coletor ([catálogo de fontes](fontes/index.md)) pode ter uma seção "Licença dos dados".
- **Nos fetchers que você instalou**: `quantilica registry export` mostra a tabela (órgão, cadência e redistribuição) e `quantilica registry export --json` traz `licenca`, `redistribuicao`, `restricao_nota`, `orgao` e `homepage` de cada um.
- **No registro público**, de qualquer lugar:

    ```python
    import json
    from urllib.request import Request, urlopen

    pedido = Request(
        "https://index.quantilica.com/registry.json",
        headers={"User-Agent": "consulta-registro"},
    )
    with urlopen(pedido, timeout=30) as resposta:
        registro = json.load(resposta)

    for fonte in registro["fetchers"]:
        print(f'{fonte["id"]:16} {fonte["redistribuicao"] or "-":9} {fonte["licenca"] or "-"}')
    ```

    O cabeçalho `User-Agent` é necessário: com o padrão do `urllib` o servidor responde 403. Cada linha impressa traz o id do coletor, a marca de redistribuição (ou `-`) e a licença registrada, por exemplo:

    ```text
    aneel            -         Open Data Commons Open Database License (ODbL)
    comex            -         Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0)
    inmet            -         Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016
    ```

- **No site do próprio órgão**: o campo `homepage` do registro aponta para a página da fonte. É ali que estão os termos em vigor.

## Fontes com redistribuição restrita {#redistribuicao-restrita}

!!! warning "Exemplo: B3"

    Os termos de uso da B3 podem restringir a coleta automatizada e a redistribuição dos dados. O `b3-fetcher` declara `redistribuicao="restrita"` e **não concede licença nenhuma** sobre o conteúdo baixado. Quem o usa é responsável por ler e respeitar esses termos, inclusive ao armazenar, compartilhar ou publicar os dados. Veja a [página do b3-fetcher](fontes/mercado-capitais/b3-fetcher.md).

A marca `restrita` é um aviso do projeto, não uma decisão jurídica: ela avisa que você deve ler os termos antes de coletar, guardar ou compartilhar os dados. O que vale é o que a fonte determina. Se você pretende publicar, vender ou repassar dados de uma fonte marcada assim, ou de qualquer fonte cuja licença você não tenha lido, resolva isso com o órgão antes.

## Uso responsável das fontes {#uso-responsavel}

Os portais públicos são recursos compartilhados e muitos já são frágeis. O que o projeto faz e o que se espera de você:

- **O cliente HTTP do projeto já se limita.** O `quantilica-core` tem uma política por host (`HostPolicy`): intervalo mínimo entre requisições, teto de conexões simultâneas (4, quando o host tem política), recuo nas respostas 429 e corte quando o host devolve uma página de manutenção; cada coletor ajusta os limites da sua fonte. As tentativas também são limitadas (5 por padrão no cliente do `quantilica-cli`, com recuo exponencial entre elas): depois disso o coletor desiste e informa o erro, em vez de insistir.
- **Não aumente o paralelismo sem necessidade.** `--workers` e `--threads` são o seu botão de pressão sobre a fonte. Reduza-os quando a fonte estiver lenta, e prefira horários fora do expediente para cargas grandes ([Status das fontes](status.md)).
- **Não repita o que já foi baixado.** O `sync` pula o que está em dia; `check` e `sync --dry-run` mostram o que seria baixado sem baixar. Evite laços com `--force`.
- **Identificação.** O cliente padrão do `quantilica-cli` envia cabeçalhos de navegador, porque vários portais atrás de firewall de aplicação recusam clientes genéricos. Isso não autoriza contornar bloqueio: se uma fonte o bloquear, pare e leia os termos dela.
- **Respeite o que a fonte pede**: limite de taxa, janela de manutenção e termos de uso valem para você mesmo que o coletor não os imponha.

## Cite a fonte {#citar-a-fonte}

Os dados são do órgão que os publica. Cite-o nas suas análises e publicações, com a página oficial e a data em que você baixou. Algumas licenças exigem atribuição (CC BY, ODbL), e outras fontes pedem a citação no próprio texto (o registro do `ibge-referencia` diz "Cite o IBGE como fonte"). O manifesto de cada arquivo tem o que a citação precisa: `url`, `fetched_at` e `sha256`. Para ver o de um arquivo:

```bash
quantilica manifests show <arquivo-ou-.manifest.json>
```

Uma citação reproduzível junta o órgão, a página oficial, a data de coleta, o `sha256` do arquivo e a versão do coletor. Para guardar a prova junto da análise, veja a [receita de time travel](guias/receitas/time-travel.md).

## Exatidão, atualidade e correções {#exatidao-e-correcoes}

- **Sem garantia.** O código é MIT e vem "como está", sem garantia de qualquer tipo. Os dados são reproduzidos como a fonte os publica: o projeto não os corrige, não os valida contra outra base e não garante que estejam exatos, completos ou atuais.
- **Atualidade.** Um dado só está atualizado até a última vez que você o baixou. A cadência esperada de cada fonte está no registro (`cadencia`), e o `fetched_at` do manifesto diz quando foi a coleta. Várias fontes republicam arquivos sem avisar e sem mudar o nome; o SHA-256 acusa a mudança, e cada versão fica preservada ao lado da anterior.
- **Erro no dado.** Se o número está errado na própria fonte, a correção cabe ao órgão. Quando ele republica, o coletor traz o arquivo novo como outra versão, e nenhuma anterior é apagada. Antes de usar, leia os "Cuidados de uso" da página de dados do dataset: eles registram o que já se conferiu.
- **Divergência entre a fonte e o que você baixou.** Se um arquivo do coletor difere do oficial e o manifesto não acusou, isso é um problema de integridade: reporte pelo caminho descrito em [Contato](#contato).
- **Erro na conversão** (o Parquet do lake não bate com o arquivo bruto): abra uma issue no repositório do coletor, com o dataset, a versão do coletor e uma linha que mostre a diferença.

## Pedidos de remoção e contato {#contato}

A Quantilica não decide o que as fontes publicam. O que se pode pedir depende do que você quer ver removido:

- **Um dado publicado pelo órgão** (inclusive dado pessoal): o pedido é ao órgão, pelos canais dele. Quando a fonte corrige o dado, o próximo `sync` traz a versão nova. As versões anteriores do **seu** acervo continuam no seu disco, porque o projeto preserva versões por padrão ("nada se apaga"); essa é uma escolha de arquivamento, não uma obrigação sua. O acervo é seu e você pode apagar versões antigas, por exemplo para cumprir um pedido de um titular.
- **Conteúdo que o projeto mantém** (texto, exemplo, esquema ou código nas páginas deste site e nos repositórios): abra uma issue no repositório afetado, ou no [`Quantilica/.github`](https://github.com/Quantilica/.github/issues) quando não souber qual é.
- **Algo que não deve ser público** (dado pessoal exposto por engano, credencial, vulnerabilidade, divergência de integridade): **não** abra issue pública. Siga a [política de segurança](https://github.com/Quantilica/.github/blob/main/SECURITY.md), que traz o contato para relatos privados.

Para dúvidas, bugs e fontes novas, veja o [guia de suporte](https://github.com/Quantilica/.github/blob/main/SUPPORT.md): bugs vão como issue no repositório do pacote afetado, com a versão, o comando e a mensagem de erro completa. O projeto é mantido em tempo livre, e as respostas são em regime de melhor esforço. A página de [perguntas frequentes](faq.md#relatar-bug) explica como montar um bom relato, e o [Contribuir](contribuir.md) cobre o resto.

## Veja também

- [Status das fontes](status.md): o que se sabe hoje sobre cada fonte
- [Documentação dos dados](normas/documentacao-dados.md): o que cada página de dataset registra (licença, dados pessoais, cuidados de uso)
- [Proveniência & Manifestos](conceitos/proveniencia.md): como provar de onde veio um arquivo
- [Perguntas frequentes](faq.md) e [Glossário](glossario.md)
