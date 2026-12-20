# Maquete da lancha Schaefer Phantom 345 para impressão 3D (600 mm) — v2

- **Comprimento total:** 600 mm (plataforma 30 + casco 558 + suporte de âncora 12)
- **Boca:** cerca de 200 mm  |  **Altura com arco radar:** 153 mm
- **Escala:** cerca de 1:17,25 (barco real: ~10,35 m × 3,40 m)
- **Mesa mínima da impressora:** 220 × 220 × 220 mm (Ender 3, Bambu A1/P1, Prusa MK4 etc.)

> As linhas são uma **reconstrução aproximada** da Schaefer Phantom 345, um express cruiser com motores Volvo D4 de centro-rabeta. Ela usa as dimensões publicadas (cerca de 10,35 m × 3,40 m) e a configuração típica do modelo: perfil baixo, para-brisa envolvente, arco radar sobre o cockpit, solário na proa, passagem no espelho de popa e janelas longas no casco. Não são as plantas do estaleiro, e o modelo não traz logotipos. Para ajustar alguma proporção, edite os parâmetros no topo de `gerar_modelo.py`.

## Prévias

![3/4 popa](previas/previa_3-4_popa.png)
![Lateral](previas/previa_lateral.png)

## Peças (`stl/`)

Todas as peças já estão orientadas para a mesa: é só abrir no fatiador.

| Arquivo | Qtd | Tamanho (mm) | Observação |
|---|---|---|---|
| `01_casco_popa.stl` | 1 | 87 × 199 × 220 | Impressa em pé sobre a face de corte, com a plataforma de popa para cima |
| `02_casco_meio.stl` | 1 | 104 × 200 × 190 | Cockpit, posto de comando e entrada da cabine |
| `03_casco_proa.stl` | 1 | 105 × 181 × 183 | Convés de proa, solário, escotilha, janelas do casco e suporte de âncora |
| `04_para_brisa.stl` | 1 | 46 × 189 × 29 | Já tem o encaixe com o formato do convés |
| `05_arco_radar.stl` | 1 | 197 × 71 × 6 | Impresso deitado; encaixa na borda com 2 pinos e fica inclinado 14° para a popa |
| `06_pino_alinhamento_x13.stl` | **13** | Ø2,9 × 19 | 11 para as emendas do casco + 2 para o arco. Também dá para usar filamento de 1,75 mm |
| `07_berco_popa.stl` / `08_berco_proa.stl` | 1 de cada | – | Suportes de exposição |
| `00_*_VISUALIZACAO.stl` | – | – | Montagem completa, **só para visualizar** (não imprima) |

## Configuração sugerida (PLA ou PETG)

- **Camada:** 0,2 mm (0,12–0,16 mm no para-brisa e no arco radar, para mais detalhe)
- **Paredes:** 3 perímetros  |  **Topo/fundo:** 4 camadas
- **Preenchimento do casco:** 8–12 % gyroid. Cada seção leva cerca de 1,2–2,0 L de volume, mas com 10 % de preenchimento o casco todo fica em torno de 0,6–0,8 kg de filamento.
- **Suportes:** não são necessários. As faces voltadas para baixo têm 45° ou menos, e os assentos, o encosto de popa e os degraus já são chanfrados por isso.
- **Aderência:** use brim de 5–8 mm nas três seções do casco, porque são peças altas.
- **Pinos:** os furos têm Ø3,3 mm. Se o pino ficar apertado, passe uma broca de 3,3 mm.

## Montagem

1. Coloque os pinos de alinhamento: **5** no corte popa/meio e **6** no corte meio/proa. Cole as três seções com cola de cianoacrilato ou epóxi.
2. Preencha as emendas com massa (massa rápida automotiva ou putty), lixe e aplique primer.
3. Cole o para-brisa na frente do cockpit. A base dele já acompanha o abaulamento do convés.
4. Encaixe 2 pinos nos furos da borda, na altura do posto de comando, e cole o arco radar com o topo inclinado para a popa.
5. Cole os berços em uma base de madeira, a 110 mm e a 400 mm do espelho de popa.

### Pintura sugerida
- Casco branco brilhante, com o fundo (abaixo do chine) em antifouling azul-marinho, preto ou cinza-grafite
- Janelas do casco e para-brisa em preto brilhante ou fumê
- Estofados em bege ou off-white e convés da plataforma em "teca" (marrom claro com riscas)

## Regenerar ou ajustar o modelo

```bash
pip install manifold3d trimesh numpy matplotlib
python3 gerar_modelo.py   # gera os STLs em stl/
python3 render.py         # gera as imagens em previas/
```

Parâmetros que você pode mudar no topo do script: `COMPRIMENTO_TOTAL`, `BOCA`, `CORTES` (onde o casco é dividido), `X_ARCO`, `ALT_ARCO`, `RAKE_ARCO`, `Z_PISO_COCKPIT` e outros.
