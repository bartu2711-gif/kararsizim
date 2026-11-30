from django.test.runner import DiscoverRunner


class SupabaseTestRunner(DiscoverRunner):
    """Always reuse the test database (same as `--keepdb`).

    Supabase's pooler (Supavisor) keeps a server connection open to every database it
    has served and reconnects immediately if it is terminated, so the test database can
    never be dropped through the pooler. Reusing it is safe: each test runs inside a
    transaction that is rolled back, and new migrations are applied on every run.
    """

    def __init__(self, *args, **kwargs):
        kwargs["keepdb"] = True
        super().__init__(*args, **kwargs)
