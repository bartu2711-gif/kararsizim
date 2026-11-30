from django.core.management.base import BaseCommand
from django.db import connection

# Supabase exposes the `public` schema through its Data API. Enabling RLS without
# policies blocks that API; Django connects as the table owner and is unaffected.
ENABLE_RLS_SQL = """
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename FROM pg_tables
           WHERE schemaname = 'public' AND tableowner = current_user LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', r.tablename);
  END LOOP;
END $$;
"""


class Command(BaseCommand):
    help = "public şemasındaki tüm tablolarda Row Level Security'yi etkinleştirir (migrate sonrası çalıştırın)."

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute(ENABLE_RLS_SQL)
            cursor.execute(
                "SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
            )
            rows = cursor.fetchall()
        for name, enabled in rows:
            self.stdout.write(f"{'RLS açık ' if enabled else 'RLS KAPALI'}  {name}")
        if all(enabled for _, enabled in rows):
            self.stdout.write(self.style.SUCCESS("Tüm tablolarda RLS etkin."))
        else:
            self.stdout.write(self.style.WARNING("Bazı tablolarda RLS kapalı (sahibi farklı olabilir)."))
