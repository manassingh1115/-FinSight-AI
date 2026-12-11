from sqlalchemy import inspect, text
from backend.database.connection import engine

def migrate():
    with engine.begin() as conn:
        for table in ('portfolios', 'watchlists'):
            conn.execute(text(f'LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE'))
            conn.execute(text(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS owner_id INTEGER REFERENCES users(id)'))
            for constraint in inspect(conn).get_unique_constraints(table):
                if constraint['column_names'] == ['name']:
                    name = conn.dialect.identifier_preparer.quote(constraint['name'])
                    conn.execute(text(f'ALTER TABLE {table} DROP CONSTRAINT {name}'))
            for index in inspect(conn).get_indexes(table):
                if index.get('unique') and index.get('column_names') == ['name'] and not index.get('duplicates_constraint'):
                    name = conn.dialect.identifier_preparer.quote(index['name'])
                    conn.execute(text(f'DROP INDEX {name}'))
            conn.execute(text(f'CREATE UNIQUE INDEX IF NOT EXISTS uq_{table}_owner_name ON {table}(owner_id, name)'))
            conn.execute(text(f'CREATE INDEX IF NOT EXISTS ix_{table}_owner_id ON {table}(owner_id)'))
            count = conn.execute(text(f'SELECT count(*) FROM {table} WHERE owner_id IS NULL')).scalar_one()
            print(f'{table}: {count} unassigned legacy records (preserved)')
    print('Ownership migration committed')

if __name__ == '__main__':
    migrate()
