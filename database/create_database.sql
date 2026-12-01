-- Run with psql -U postgres -f database/create_database.sql
-- Replace cyberrisk role password before use. This SQL only creates role/database;
-- tables are created via Alembic or database/schema.sql, not both.
CREATE ROLE cyberrisk LOGIN PASSWORD 'CHANGE_ME';
CREATE DATABASE cyberrisk OWNER cyberrisk ENCODING 'UTF8';
