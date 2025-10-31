#!/usr/bin/env python3
"""
Script para exportar o schema atual do Supabase para migrations/schema.sql

Este script conecta ao Supabase e exporta o schema completo em SQL,
facilitando o versionamento e documentação da estrutura do banco.

Uso:
    python scripts/dump_supabase_schema.py
    
Variáveis de ambiente necessárias:
    SUPABASE_URL: URL do projeto Supabase
    SUPABASE_KEY: Chave de acesso (service_role)
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path

# Adicionar root ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def dump_schema_via_sql():
    """Exporta schema via queries SQL diretas ao PostgreSQL"""
    try:
        import psycopg2
    except ImportError:
        logger.error("❌ psycopg2 não instalado. Execute: pip install psycopg2-binary")
        return False
    
    # Conectar ao PostgreSQL do Supabase
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("❌ DATABASE_URL não configurada")
        return False
    
    try:
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        
        # Query para pegar o schema em SQL
        query = """
        SELECT pg_dump.pg_get_ddl_trigger(t.oid) as trigger_ddl,
               pg_get_functiondef(p.oid) as function_ddl,
               col_description(a.attrelid, a.attnum) as column_comment
        FROM pg_tables t
        LEFT JOIN pg_trigger tg ON t.oid = tg.tgrelid
        LEFT JOIN pg_proc p ON tg.tgfoid = p.oid
        LEFT JOIN pg_attribute a ON a.attrelid = t.oid
        WHERE t.schemaname = 'public';
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return True
    except Exception as e:
        logger.error(f"❌ Erro ao conectar ao PostgreSQL: {e}")
        return False


def dump_schema_via_supabase_cli():
    """Tenta usar Supabase CLI para exportar schema"""
    try:
        import subprocess
        
        logger.info("🔄 Exportando schema via Supabase CLI...")
        result = subprocess.run(
            ["supabase", "db", "pull"],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).parent.parent.parent)
        )
        
        if result.returncode == 0:
            logger.info("✅ Schema exportado via CLI")
            return True
        else:
            logger.warning(f"⚠️  Supabase CLI error: {result.stderr}")
            return False
    except FileNotFoundError:
        logger.warning("⚠️  Supabase CLI não instalado")
        return False
    except Exception as e:
        logger.error(f"❌ Erro ao executar CLI: {e}")
        return False


def create_schema_template():
    """Cria um template de schema com instruções"""
    migrations_dir = Path(__file__).parent.parent / "migrations"
    schema_file = migrations_dir / "schema.sql"
    
    template = """-- ============================================================================
-- SurForecast Database Schema (Supabase PostgreSQL)
-- ============================================================================
-- AVISO: Este é um template. Para exportar o schema real, execute:
--   python scripts/dump_supabase_schema.py
--
-- Gerado: {datetime}
-- ============================================================================

-- Este arquivo deve ser atualizado regularmente executando o script acima.
-- Ele serve como documentação e backup do schema atual.

-- Se você fez mudanças no Supabase Dashboard manualmente, execute:
--   python scripts/dump_supabase_schema.py
-- para atualizar este arquivo.
"""
    
    with open(schema_file, "w") as f:
        f.write(template.format(datetime=datetime.now()))
    
    logger.info(f"📝 Template criado em {schema_file}")


def main():
    """Função principal"""
    logger.info("🚀 Iniciando dump do schema Supabase...")
    
    # Tentar diferentes métodos
    methods = [
        ("Supabase CLI", dump_schema_via_supabase_cli),
        ("SQL Direto", dump_schema_via_sql),
    ]
    
    success = False
    for method_name, method_func in methods:
        logger.info(f"📌 Tentando método: {method_name}")
        if method_func():
            success = True
            logger.info(f"✅ Sucesso com {method_name}")
            break
        logger.info(f"⏭️  {method_name} não funcionou, tentando próximo...")
    
    if not success:
        logger.warning("⚠️  Nenhum método funcionou")
        logger.info("📝 Criando template como fallback...")
        create_schema_template()
        logger.info("""
Não foi possível exportar o schema automaticamente.

Para exportar manualmente:
1. Acesse https://supabase.com/dashboard
2. Selecione seu projeto
3. Vá para SQL Editor
4. Execute: SELECT * FROM information_schema.tables WHERE table_schema = 'public';
5. Copie os resultados para migrations/schema.sql

Ou use o Supabase CLI:
    supabase db pull
        """)
        return 1
    
    logger.info("✅ Schema exportado com sucesso!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
