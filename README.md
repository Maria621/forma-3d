# Forma 3D

**Quanto cobrar por uma peça e quando começar a próxima impressão?** O Forma reúne orçamento e produção para um pequeno estúdio com uma impressora 3D. O operador informa peso e tempo estimados pelo fatiador, simula o preço e envia a peça à fila sem redigitar os dados.

![Painel de produção com vaso em andamento e quatro peças na fila](docs/1440.jpg)

[Ver versão para celular](docs/390.jpg) · [Regras de cálculo](app/domain.py) · [Testes](tests)

## Experimente em dois minutos

Use Python 3.12 e execute na raiz do projeto. No Windows, troque o comando de ativação por `.venv\Scripts\Activate.ps1` no PowerShell.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:create_app --factory
```

Abra [o painel local](http://127.0.0.1:8000) ou explore a [API interativa](http://127.0.0.1:8000/docs).

1. Na **Calculadora**, simule 100 g a R$ 110/kg e 120 minutos a R$ 4,50/h. O custo é R$ 20,00. Com acréscimo de 60%, o preço sugerido é R$ 32,00.
2. Selecione **Usar em nova impressão**, dê um nome à peça e adicione à fila.
3. Conclua o vaso de demonstração e inicie a nova peça. Recarregue a página para verificar a persistência.
4. Abra **Histórico** para conferir peças concluídas e canceladas.

## Decisões de engenharia

| Camada | Responsabilidade |
| --- | --- |
| [Interface](web) | Módulos JavaScript nativos, HTML e CSS responsivo. O navegador descarta respostas antigas da calculadora quando os valores mudam rapidamente. |
| [API](app/main.py) | FastAPI serve a interface e recebe os comandos na mesma origem. Dados inválidos retornam 422, peças ausentes 404 e conflitos 409. |
| [Domínio](app/domain.py) | Validação com Pydantic e cálculo em centavos inteiros. Material e máquina são arredondados individualmente, com meio centavo para cima. O acréscimo incide sobre o custo. |
| [Persistência](app/store.py) | SQLite serializa as mudanças de etapa em transação. Um índice único parcial impede duas peças em impressão, inclusive com solicitações concorrentes. |

**Fluxo de produção.** Cada peça entra na fila. O operador pode cancelar uma peça em espera ou iniciar qualquer uma quando a máquina estiver livre. O tempo decorrido gera uma estimativa de progresso. A conclusão exige confirmação manual. O resumo soma apenas as peças em espera.

**Design.** As quatro ilustrações foram modeladas e renderizadas em Blender para este projeto. São referências visuais escolhidas no cadastro. Os controles preservam rótulos textuais em telas pequenas.

## Qualidade

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m unittest discover -v
```

A suíte usa bancos temporários. Ela verifica cálculo, arredondamento, validação, persistência, transições e concorrência. O teste de ponta a ponta abre o Chromium, verifica a largura em 320, 390, 820 e 1440 px e percorre o fluxo de produção no menor tamanho. Para usar outro executável do Chromium, defina a variável `CHROMIUM`.

## Escopo

Aplicação local de portfólio, com dados fictícios na primeira execução. Para iniciar sem exemplos, defina `FORMA_DEMO=0` e aponte `FORMA_DB` para um novo arquivo SQLite. O padrão é `forma.sqlite`.

O preço cobre os itens informados. Inclua energia e desgaste na tarifa de máquina se forem relevantes. O sistema não se conecta à impressora. A API é de uso local e não tem autenticação. Antes de hospedá-la para terceiros, implemente controle de acesso e isolamento dos dados por estúdio.
