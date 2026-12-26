import datetime as dt
import pathlib
import tempfile
import unittest
from audit_contributions import GitHubClient, parse_readme, safe_text, sync_readme_stars
class SearchTests(unittest.TestCase):
    def test_split_limit(self):
        gh=GitHubClient(search_delay=0)
        calls=[]
        def mock(q,paginate):
            calls.append((q,paginate))
            if "created:" not in q:
                return {"total_count":1200,"items":[]}
            start=q.split("created:")[1].split("..")[0]
            base=0 if start=="2007-01-01" else 600
            return {"total_count":600,"items":[{"id":i} for i in range(base,base+(600 if paginate else 100))]}
        gh._search=mock
        self.assertEqual(len({i["id"] for i in gh.search_issues("is:pr is:merged author:test")}),1200)
        self.assertEqual(gh.incomplete,[])
        self.assertEqual(sum(p for _,p in calls),2)
    def test_incomplete_count(self):
        gh=GitHubClient(search_delay=0)
        gh._search=lambda q,p: {"total_count":101,"items":[{"id":1}]}
        gh.search_issues("is:pr")
        self.assertTrue(gh.incomplete)
    def test_shelf_math(self):
        r=parse_readme(pathlib.Path("README.md"))
        self.assertEqual(r["header_count"],len(r["listed_repos"]))
        self.assertEqual(r["header_stars"],sum(r["listed_repos"].values()))
    def test_safe_issue_text(self):
        self.assertNotIn("@",safe_text("@someone\n![x](https://example.com)"))
        self.assertNotIn("\n",safe_text("@someone\nhello"))
if __name__=="__main__": unittest.main()
