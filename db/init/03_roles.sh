#!/bin/bash
# Creates a least-privilege role for the MCP server.
# Shell script (not .sql) so it can read the password from env vars.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE ROLE ${MCP_DB_USER} LOGIN PASSWORD '${MCP_DB_PASSWORD}';

    GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO ${MCP_DB_USER};
    GRANT USAGE ON SCHEMA helpdesk TO ${MCP_DB_USER};

    -- Read-only on employee data
    GRANT SELECT ON helpdesk.employees,
                    helpdesk.leave_balances,
                    helpdesk.it_assets TO ${MCP_DB_USER};

    -- Tickets: can create and read, never update or delete
    GRANT SELECT, INSERT ON helpdesk.tickets TO ${MCP_DB_USER};
    GRANT USAGE ON SEQUENCE helpdesk.tickets_ticket_id_seq TO ${MCP_DB_USER};
EOSQL