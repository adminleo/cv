"""Guards on the public CV.  python3 -m unittest test_cv -v

The denylist is the important one. The rule for this repository is that
employers are named and clients are described, because naming a client on a
public page is the client's decision and not mine. A rule nobody checks stops
holding the first time someone edits the YAML in a hurry, so it is checked here.
"""
import pathlib
import re
import unittest

import yaml

import build

ROOT = pathlib.Path(__file__).parent
CV = yaml.safe_load((ROOT / "cv.yaml").read_text(encoding="utf-8"))
# Both editions carry the same claims and the same rule about clients, so both
# face the same guards. A denylist that only reads the English page would miss
# a client named in German, which is the likelier mistake: the German text is
# the one written closer to how I talk about the work.
EDITIONS = {lang: yaml.safe_load((ROOT / f).read_text(encoding="utf-8"))
            for lang, f in build.EDITIONS if (ROOT / f).exists()}

# Clients and customers, never to appear in the rendered page.
# Employers (Creativate, Camsol, Karla, Bornhäußer & Friends) are deliberately absent here.
CLIENTS = ["Fresenius", "Aareal", "Börse Stuttgart", "Kassel", "ADAC",
           "Aramark", "Hugo Boss", "ING", "WDR", "Valisory", "KI-MAX",
           "Saxess", "DIHK", "Gasvisor", "CheckMe", "Skulup", "Ähdus"]

# Personal data that stays off a public page. Email and LinkedIn are published
# deliberately; a postal address and a phone number are not.
PRIVATE_HINTS = ["+49", "Straße", "Strasse", "str.", "@gmail"]

# The portrait and the logos are embedded as base64, and base64 is an alphabet
# of letters, digits, "+" and "/" — so a long enough blob contains "+49", and
# "ING" too, purely by chance. It did: the logo strip broke this file's own
# phone-number check on its first push. The denylists are about prose, so they
# read the page with the embedded bytes taken out.
DATA_URI = re.compile(r"data:[a-z/+-]+;base64,[A-Za-z0-9+/=]+")


def prose(page: str) -> str:
    return DATA_URI.sub("", page)


class PublicCV(unittest.TestCase):
    def setUp(self):
        self.page = prose(build.render(CV))
        self.pages = {lang: prose(build.render(cv, (), lang))
                      for lang, cv in EDITIONS.items()}

    def test_no_client_is_named(self):
        # word boundaries, or a short acronym like ING matches "banking"
        for lang, page in self.pages.items():
            hits = [c for c in CLIENTS
                    if re.search(rf"\b{re.escape(c)}\b", page, re.I)]
            self.assertEqual(hits, [], f"client names leaked into {lang}: {hits}")

    def test_no_address_or_phone(self):
        for lang, page in self.pages.items():
            hits = [h for h in PRIVATE_HINTS if h.lower() in page.lower()]
            self.assertEqual(hits, [], f"private contact details leaked into {lang}: {hits}")

    def test_both_editions_say_the_same_things(self):
        """Not a translation check — a structure check. A section that exists
        in one language and not the other is a page that quietly says less to
        half its readers."""
        shape = {lang: (len(cv["experience"]), len(cv["skills"]),
                        len([x for x in cv["projects"] if x.get("featured")]),
                        len(cv["languages"]), len(cv["publications"]),
                        len(cv["kpis"]), len(cv["credentials"]),
                        len(cv["certificates"]), len(cv["engagement"]))
                 for lang, cv in EDITIONS.items()}
        self.assertEqual(len(set(shape.values())), 1, shape)

    def test_every_edition_offers_the_other_one(self):
        nav = [("en", "index.html", "English"), ("de", "de.html", "Deutsch")]
        for lang, cv in EDITIONS.items():
            page = build.render(cv, nav, lang)
            self.assertIn('class="topbar"', page)
            self.assertIn('href="de.html"', page)
            self.assertIn('href="index.html"', page)
            self.assertIn(f'class="flag on" href="{dict((a, b) for a, b, _ in nav)[lang]}"', page)

    def test_print_goes_back_to_light(self):
        """A dark CV on paper is a wasted cartridge. Whatever the screen was,
        the print block resets the palette."""
        page = build.render(CV)
        block = page[page.index("@media print{"):]
        self.assertIn('--bg:#fff', block)

    def test_contact_is_email_and_links_only(self):
        p = CV["person"]
        self.assertIn("@", p["email"])
        self.assertNotIn("phone", p)
        self.assertNotIn("address", p)

    def test_every_role_has_company_and_period(self):
        for r in CV["experience"]:
            self.assertTrue(r.get("company"), r["title"])
            self.assertTrue(r.get("period"), r["title"])

    def test_all_prose_is_text_not_structure(self):
        # YAML reads an unquoted "Topic: detail" as a mapping, so the bullet
        # silently becomes a dict and renders as a Python literal on the page.
        for r in CV["experience"]:
            for b in r.get("bullets") or []:
                self.assertIsInstance(b, str, f"{r['title']}: {b!r}")
        for s in CV["skills"]:
            for i in s["items"]:
                self.assertIsInstance(i, str, f"{s['group']}: {i!r}")

    def test_no_python_literal_reaches_the_page(self):
        for marker in ("{'", "': '", "[{"):
            self.assertNotIn(marker, self.page,
                             f"structure leaked into rendered text: {marker}")

    def test_every_project_declares_its_stack(self):
        for p in CV["projects"]:
            self.assertTrue(p.get("tech"), p["title"])

    def test_page_renders_each_section(self):
        for heading in ("Experience", "Skills", "Selected projects",
                        "Education", "Languages", "Research"):
            self.assertIn(heading, self.page)

    def test_every_competence_names_where_it_is_evidenced(self):
        """The rule that replaced the bars. A cluster of chips with no source
        is a list anybody could type; the line underneath is what makes it a
        claim about this career. A group that loses its `proof` loses the
        point of the section, and nothing on the page would show it."""
        for g in CV["skills"]:
            self.assertTrue(g.get("proof"), f"no source: {g['group']}")
            self.assertIn(build.e(g["proof"]), self.page, g["group"])

    def test_no_self_assessment_scale_is_left_on_the_page(self):
        """Loom feedback, 03.12.2026: a bar on a self-assessment claims a
        precision nobody audited. The order carries it instead — so neither the
        markup nor the old percentages may come back."""
        for gone in ("bar-f", "bar-t", 'class="bar"', "width:95%", "width:90%"):
            self.assertNotIn(gone, self.page, gone)
        for cv in EDITIONS.values():
            self.assertNotIn("strengths", cv)
            for l in cv["languages"]:
                self.assertNotIn("bar", l, l)

    def test_every_credential_carries_its_sentence(self):
        """A ministry logo says something was funded and nothing about what, by
        whom or when. The note is the part a reader can check, so no mark goes
        on the page without one."""
        for c in CV["credentials"]:
            self.assertTrue(c.get("note"), c["label"])
            self.assertIn(build.e(c["note"]), self.page, c["label"])
            self.assertTrue(c.get("logo") or c.get("marks"), c["label"])

    def test_the_data_science_programme_is_its_own_entry(self):
        """It is a full-time activity, so it belongs in the timeline rather
        than in a subordinate clause of another role — and among the
        certificates, because that is where a reader looks for it."""
        for cv in EDITIONS.values():
            wbs = [r for r in cv["experience"] if "WBS" in r["company"]]
            self.assertEqual(len(wbs), 1, "the programme is not in the timeline")
            bodies = " ".join(c["body"] for c in cv["certificates"])
            self.assertIn("WBS", bodies)

    def test_every_certificate_says_what_it_is_and_where_to_check_it(self):
        """A line that reads "Certified ExO Consultant" and stops is a word a
        reader cannot do anything with: the sentence says what the programme
        was, and the link lets them look the issuing body up themselves."""
        for lang, cv in EDITIONS.items():
            page = build.render(cv, lang_code=lang)
            for c in cv["certificates"]:
                self.assertTrue(c.get("note"), c["name"])
                self.assertIn(build.e(c["note"]), page, c["name"])
                if c["body"] != "Futury":
                    self.assertTrue(c.get("url", "").startswith("https://"), c["name"])
                    self.assertIn(c["url"], page, c["name"])

    def test_the_membership_logos_are_backed_by_what_i_actually_do_there(self):
        """The logos in the sidebar only say "member". The three working groups
        are the contribution, so they belong in the body in words."""
        for lang, cv in EDITIONS.items():
            page = build.render(cv, lang_code=lang)
            groups = next(x for x in cv["engagement"] if "KI" in x["name"])
            self.assertIn(build.e(groups["note"]), page)
            for word in (("Wissensgraphen", "KI-Betrieb", "Bildung") if lang == "de"
                         else ("knowledge graphs", "locally", "education")):
                self.assertIn(word, groups["note"], word)
            rotaract = next(x for x in cv["engagement"] if "Rotaract" in x["name"])
            self.assertIn(build.e(rotaract["role"]), page)

    def test_the_research_allowance_names_what_was_researched(self):
        """A seal on its own is an authority's logo. What makes it worth the
        space is the subject it was granted for, so the certificate, the KPI
        and the project it belongs to have to say the same word."""
        for lang, cv in EDITIONS.items():
            word = "neurosymbolisch" if lang == "de" else "neurosymbolic"
            seal = next(c for c in cv["credentials"] if "FZulG" in c["note"])
            self.assertIn(word, seal["note"].lower(), lang)
            kpi = next(k for k in cv["kpis"] if "BSFZ" in k["figure"])
            self.assertIn(word, kpi["label"].lower(), lang)
            proj = next(p for p in cv["projects"] if word in p["title"].lower())
            self.assertIn("BSFZ", proj["period"], lang)

    def test_every_pin_is_on_the_map(self):
        for pin in CV.get("map", {}).get("pins", []):
            self.assertTrue(-180 <= pin["lon"] <= 180, pin)
            self.assertTrue(-58 <= pin["lat"] <= 84, f"outside the drawn band: {pin}")

    def test_orcid_is_linked(self):
        self.assertIn("orcid.org", self.page)


class TestTheOnlineAddress(unittest.TestCase):
    """The QR code is gone — Loom feedback, 03.12.2026: nobody takes a phone
    out to read a CV. What has to survive is the address itself, written out
    and clickable."""

    def test_the_page_gives_the_address_as_a_link(self):
        page = build.render(EDITIONS["de"], lang_code="de")
        self.assertIn('href="https://adminleo.github.io/cv"', page)
        self.assertNotIn("<svg class=\"qr\"", page)


class TestThePortrait(unittest.TestCase):
    """The page is one file. The photo has to travel inside it."""

    def setUp(self):
        # The one class that wants the embedded bytes left in.
        self.page = build.render(CV)

    def test_the_photo_is_embedded_not_linked(self):
        self.assertIn("data:image/png;base64,", self.page)

    def test_no_image_is_fetched_from_elsewhere(self):
        """A CV that loads its portrait from a server is one deploy away from
        showing a recruiter a broken image. It has happened to the email
        signature three times."""
        for tag in re.findall(r"<img[^>]*>", self.page):
            self.assertIn("data:image/", tag, f"image fetched remotely: {tag[:80]}")

    def test_the_page_still_builds_without_a_photo(self):
        self.assertIsInstance(build.photo(), str)



if __name__ == "__main__":
    unittest.main()
