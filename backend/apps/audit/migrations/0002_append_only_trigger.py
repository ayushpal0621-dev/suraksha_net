from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE FUNCTION audit_reject_mutation() RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'audit records are append-only';
                END;
                $$ LANGUAGE plpgsql;
                CREATE TRIGGER audit_log_append_only
                BEFORE UPDATE OR DELETE ON audit_auditlog
                FOR EACH ROW EXECUTE FUNCTION audit_reject_mutation();
            """,
            reverse_sql="""
                DROP TRIGGER IF EXISTS audit_log_append_only ON audit_auditlog;
                DROP FUNCTION IF EXISTS audit_reject_mutation();
            """,
        )
    ]
