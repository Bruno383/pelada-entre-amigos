PELADA ENTRE AMIGOS

COMO EXECUTAR NO WINDOWS
1. Abra o CMD dentro desta pasta.
2. (Opcional) Ative seu ambiente virtual: venv\Scripts\activate
3. Instale as dependências: python -m pip install -r requirements.txt
4. Inicie: python app.py
5. Abra: http://127.0.0.1:5000

RECURSOS
- Cadastro e remoção de participantes.
- Cronômetro com duração inicial de 7 minutos, ajustável.
- Escolha da quantidade de jogadores por time.
- Sorteio automático de quantos times forem necessários conforme a lista.
- Placar por time, registro e desfazer gols.
- Troca manual de jogadores entre times.
- Histórico das partidas.

O sorteio divide os participantes em grupos do tamanho escolhido. O último time pode ficar com menos jogadores se o total não for divisível exatamente.
