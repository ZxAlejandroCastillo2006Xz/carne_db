from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("carnets", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE carnets_solicitudcarnet
                  MODIFY fecha_creacion DATETIME(6) NOT NULL
                    DEFAULT CURRENT_TIMESTAMP(6),
                  MODIFY fecha_modificacion DATETIME(6) NOT NULL
                    DEFAULT CURRENT_TIMESTAMP(6)
                    ON UPDATE CURRENT_TIMESTAMP(6);
            """,
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]