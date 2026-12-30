# Migrations

The root `scripts/001_*.sql` through `scripts/008_*.sql` files are the existing application upgrade scripts. They are kept in their current location to avoid maintaining duplicate copies.

`../schema.sql` is a structure snapshot of the connected MySQL database and represents its current state. Do not run the historical scripts on a database that already matches this snapshot. This task did not execute or modify any migration.
