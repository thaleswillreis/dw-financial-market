import pandas as pd


class IbovQuotesTransformer:
    def to_long(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Nomeia os níveis do MultiIndex de colunas para referenciá-los
        # explicitamente no stack (campo: Open/High/Low/Close/... | ticker)
        df.columns.names = ["field", "ticker"]

        # "Empilha" o nível de ticker das colunas para as linhas,
        # transformando cada combinação (data, ticker) em um registro
        # com todos os campos como colunas normais
        df_long = (
            df.stack(level="ticker", future_stack=True)
            .reset_index()
            .rename(columns={"Date": "date"})
        )

        # Padroniza os nomes das colunas para snake_case
        df_long.columns = [
            str(col).strip().lower().replace(" ", "_") for col in df_long.columns
        ]

        # Remove o sufixo '.SA' do ticker para o padrão nacional
        df_long["ticker"] = df_long["ticker"].str.replace(".SA", "", regex=False)

        # Descarta combinações (data, ticker) sem preço de fechamento
        df_long = df_long.dropna(subset=["close"])

        # Garante uma ordem de colunas fixa e previsível na saída
        column_order = [
            "date",
            "ticker",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "dividends",
            "stock_splits",
        ]
        existing_columns = [c for c in column_order if c in df_long.columns]
        df_long = df_long[existing_columns]

        # Ordena por data e ticker
        df_long = df_long.sort_values(by=["date", "ticker"]).reset_index(drop=True)

        return df_long