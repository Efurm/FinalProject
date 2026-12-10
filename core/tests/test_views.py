from django.test import TestCase
from django.urls import reverse

TMDB_NOTICE = (
    "Watchparty uses TMDB and the TMDB APIs but is not endorsed, certified, "
    "or otherwise approved by TMDB."
)


class PublicPagesUseSharedLayoutTests(TestCase):
    """PRD stories 6 and 77: public pages render in the shared layout, which
    loads htmx, sends the CSRF token with htmx requests and credits TMDB."""

    def test_public_pages_render_in_shared_layout(self):
        for url_name in ("core:home", "core:about"):
            with self.subTest(page=url_name):
                response = self.client.get(reverse(url_name))
                content = response.content.decode()

                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "base.html")
                # htmx 2, served locally by django-htmx's {% htmx_script %}
                self.assertIn("django_htmx/htmx-2.min.js", content)
                # CSRF token sent with every htmx request, set on <body>
                self.assertRegex(
                    content, r"<body[^>]*hx-headers='\{\"x-csrftoken\": \"[^\"]+\"\}'"
                )
                self.assertIn(TMDB_NOTICE, content)
                # Phase 12: the official TMDB logo replaces the placeholder (PRD story 77).
                self.assertIn('<img class="tmdb-logo" src="/static/img/tmdb-logo.svg" alt="TMDB logo"', content)
                self.assertNotIn('class="tmdb-mark"', content)
