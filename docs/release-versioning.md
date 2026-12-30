# Versionamento de releases do Lyra OS

## Política oficial

Desde a decisão do mantenedor em 13/10/2026, a versão do Lyra OS segue a
versão do openSUSE Leap usado como base: o Lyra OS construído sobre o Leap
`16.1` é o Lyra OS `16.1`. O formato é `MAJOR.MINOR[.PATCH]`.

- `MAJOR.MINOR`: idêntico ao Leap base (`16.1`, `16.2`, ...);
- `PATCH`: correção, manutenção ou respin da mesma release, de uso
  exclusivo do Lyra (o Leap não tem patch level).

Uma versão nova do Leap determina a próxima versão minor do Lyra. Datas
pertencem ao roadmap ou ao `BUILD_ID`, nunca à versão comercial.

Até 18/10/2026 o Desktop e o Server eram numerados `1.1`, com versionamento
independente do Leap. Nenhum artefato `1.1-rc.1` ou `1.1` estável foi
publicado; o ciclo que estava em RC foi renumerado para `16.1` antes da
primeira candidata assinada. Tags, ISOs e notas `1.1-alpha.*` já publicadas
permanecem como registro histórico e não são renomeadas.

## Geração atual

- geração: **Lyra OS 16 — Odisseia**;
- primeira versão estável planejada: **Lyra OS 16.1 — Odisseia**;
- base tecnológica da 16.1: **openSUSE Leap 16.1**;
- arquitetura inicial: **x86_64**.

O codename identifica toda a geração: qualquer release `16.x` continua sendo
Odisseia. Desktop e Server compartilham essa identidade, embora possuam gates e
ciclos de publicação independentes (o Server usa o codinome Delos).

## Pré-releases

| Comunicação | Identificador técnico |
|---|---|
| Lyra OS 16.1 Alpha 1 | `16.1-alpha.1` |
| Lyra OS 16.1 Beta 1 | `16.1-beta.1` |
| Lyra OS 16.1 RC1 | `16.1-rc.1` |
| Lyra OS 16.1 RC2 | `16.1-rc.2` |
| Lyra OS 16.1 RC3 | `16.1-rc.3` |
| Lyra OS 16.1 | `16.1` |
| Lyra OS 16.1.1 | `16.1.1` |

O ciclo 16.1 do Desktop vai da Alpha 8 (publicada como `1.1-alpha.8`)
diretamente para a `16.1-rc.1`, sem Beta. A `16.1-rc.2`, aberta em
24/10/2026, leva o vegad 5.1.39 à candidata. A `16.1-rc.3` (decisão de
30/10/2026) é a candidata final: sai antecipada, fica congelada e é promovida
por tag à `16.1` estável em 03/11/2026, dia do GA do openSUSE Leap 16.1
(data antecipada em 02/11/2026), sem rebuild.

A `16.1.1` (decisão de 30/12/2026, antes chamada de "16.1-1" nos registros) é
o respin de janeiro de 2027: mesma base Leap 16.1, com os pacotes atualizados
e as correções acumuladas desde a ISO de 14/11/2026.

## Fonte canônica e metadados

`release.toml` separa versão, estágio, geração, base e identidade do artefato.
`scripts/release.py render` deriva o KIWI, a interface do instalador e
`/usr/lib/lyra-os/release`; arquivos gerados não devem ser editados à mão.
O RPM `lyra-release` (`packaging/lyra-release/`) carrega a mesma versão em
`/usr/lib/lyra-os/product-release` e deve ser publicado antes de uma imagem
que a anuncie.

`VERSION_ID` contém a versão do produto, `VERSION_CODENAME` contém
`odisseia`, `BUILD_ID` identifica a data do build e `IMAGE_VERSION`
identifica a candidata completa. `LYRA_BASE_VERSION_ID` conserva a versão do
Leap base, que coincide com `MAJOR.MINOR` do Lyra.

ISOs usam `LyraOS-Desktop-16.1-rc.3-x86_64.iso` em candidatas e
`LyraOS-Desktop-16.1-x86_64.iso` na release estável.

## Compatibilidade, promoção e suporte

Tags, evidências e release notes já publicados com versões calendário ou com o
esquema `1.x` continuam como registros históricos. O upgrade deve aceitá-los
somente como origens legadas explícitas; nenhuma candidata nova usa os
esquemas antigos. O Lyra Upgrade aceita a transição `1.1` → `16.1` porque a
versão de destino é maior que a de origem.

Uma versão é publicada quando passa pelos critérios de qualidade, não porque uma
data chegou. O suporte da base openSUSE e o suporte de uma release Lyra são
distintos.

O Lyra OS **não é uma rolling release**: cada versão `MAJOR.MINOR` é uma
release fixa. **Cada release da geração 16.x tem 2 anos de suporte**, contados
da publicação da versão estável. A política vale para toda a organização
([ciclo de releases e suporte](https://github.com/lyra-os-linux/.github/blob/main/SUPPORT.md#ciclo-de-releases-e-suporte)).

## Fluxo de git da release

Só as edições têm release. Componentes como o Vega, o Beam e o Sulafat não
pertencem a uma release: continuam sendo desenvolvidos na `main` de cada
repositório, com versão própria.

- `main`: desenvolvimento da próxima versão (16.2).
- `v16.1`: tag anotada no commit promovido, igual ao da última RC. Ela nunca é
  apagada nem movida.
- `release/16.1`: criada a partir de `v16.1` para manter a release durante os
  2 anos de suporte. As correções entram por pull request. Uma correção que
  também vale para a `main` entra primeiro nela e vai para a release com
  `git cherry-pick -x`. Cada versão de correção recebe a tag `v16.1.N`.
- Rulesets do GitHub: as tags `v*` não podem ser apagadas nem movidas; as
  branches `release/*` não podem ser apagadas nem receber force-push, e
  mudanças entram só por pull request.

Quando o suporte da 16.1 terminar, a branch `release/16.1` e as tags continuam
no repositório, como registro.

O lançamento está previsto para **3 de novembro de 2026**, sempre condicionado
ao gate completo. Artefatos legados serão preservados e republicados com nomes
semânticos, mantendo checksums, assinaturas e proveniência verificáveis.
