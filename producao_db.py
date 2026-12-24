"""Consultas somente leitura para o Diário de Lavra (Supabase/PostgreSQL)."""
import os
from datetime import date
from sqlalchemy import create_engine, text


def _url():
    url = os.getenv('DATABASE_URL', '').strip()
    if not url:
        try:
            import streamlit as st
            url = str(st.secrets.get('DATABASE_URL', '')).strip()
        except (ImportError, FileNotFoundError, KeyError):
            pass
    if not url:
        try:
            from dotenv import load_dotenv
            load_dotenv()
            url = os.getenv('DATABASE_URL', '').strip()
        except ImportError:
            pass
    if not url:
        raise RuntimeError('Configure DATABASE_URL nos Secrets ou no .env local.')
    if url.startswith('postgres://'):
        url = 'postgresql://' + url[len('postgres://'):]
    if url.startswith('postgresql://'):
        url = 'postgresql+psycopg://' + url[len('postgresql://'):]
    if not url.startswith('postgresql+psycopg://'):
        raise ValueError('DATABASE_URL deve apontar para PostgreSQL.')
    return url


def buscar_producao(dia: date):
    """Retorna valores comprováveis e estados observados; nunca escreve no banco."""
    if not isinstance(dia, date):
        raise ValueError('Data inválida.')
    engine = create_engine(_url(), pool_pre_ping=True, connect_args={'options': '-c default_transaction_read_only=on'})
    try:
        with engine.connect() as con:
            brit = con.execute(text('''
                SELECT COUNT(*) AS n,
                  COALESCE(SUM(qtd_rompedor),0) AS carradas_rompedor,
                  COALESCE(SUM(qtd_desmonte),0) AS carradas_desmonte,
                  COALESCE(SUM(GREATEST(hor_final-hor_inicial,0)),0) AS horas,
                  COALESCE(SUM(qtd_rompedor*carrada_media_rompedor + qtd_desmonte*carrada_media_desmonte),0) AS rom
                FROM public.britador WHERE data=:dia'''), {'dia':dia}).mappings().one()
            atividades = con.execute(text('''
                SELECT equipamento, turno, atividade,
                  COALESCE(SUM(GREATEST(hor_final-hor_inicial,0)),0) AS horas
                FROM public.escavadeiras WHERE data=:dia
                GROUP BY equipamento, turno, atividade'''), {'dia':dia}).mappings().all()
            total_tiros = con.execute(text('SELECT COALESCE(SUM(tonelagem),0) FROM public.tiros')).scalar_one()
            total_rom = con.execute(text('''SELECT COALESCE(SUM(qtd_rompedor*carrada_media_rompedor + qtd_desmonte*carrada_media_desmonte),0) FROM public.britador''')).scalar_one()
            tiros_dia = con.execute(text('SELECT COUNT(*) FROM public.tiros WHERE data=:dia'), {'dia':dia}).scalar_one()
    finally:
        engine.dispose()
    horas_limpeza = 0.0
    horas_rompedor = 0.0
    for row in atividades:
        atividade = str(row['atividade'] or '').strip().casefold()
        horas = float(row['horas'] or 0)
        if atividade == 'limpeza':
            horas_limpeza += horas
        elif atividade == 'rompedor':
            horas_rompedor += horas
    carradas_rompedor = float(brit['carradas_rompedor'])
    carradas_desmonte = float(brit['carradas_desmonte'])
    total_carradas = carradas_rompedor + carradas_desmonte
    secundario = (100.0 * carradas_rompedor / carradas_desmonte) if carradas_desmonte > 0 else None
    estados = {}
    for row in atividades:
        equip = str(row['equipamento']).strip().upper()
        turno = str(row['turno']).strip()
        estados.setdefault((equip, turno), []).append(str(row['atividade']).strip())
    return {
        'britagem': float(brit['horas']),
        'consumida': float(brit['rom']),
        'mina': float(total_tiros) - float(total_rom),
        'limpeza': horas_limpeza,
        'rompedor': horas_rompedor,
        'secundario': secundario,
        'secundario_sem_carradas': carradas_desmonte == 0,
        'atividades': estados,
        'registros_britador': int(brit['n']),
        'tiros_dia': int(tiros_dia),
    }
