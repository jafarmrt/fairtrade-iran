"""The admin's one-page user form and the role column in the user list (core/users.py)."""

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase

from home.management.commands import seed_data as data
from members.models import Member


class UserFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", stdout=open("/dev/null", "w"))
        cls.admin = User.objects.create_superuser("root", "root@example.org", "pw-12345")
        cls.group = {g.name: g for g in Group.objects.all()}
        cls.armoz = Member.objects.get(slug="armoz")

    def setUp(self):
        self.client.force_login(self.admin)

    def post(self, url="/admin/users/new/", **extra):
        values = {"username": "maryam", "email": "maryam@example.org", "first_name": "مریم", "last_name": "کریمی",
                  "password1": "Taft-2041-x", "password2": "Taft-2041-x", "is_active": "on", **extra}
        response = self.client.post(url, values)
        if response.status_code != 302:
            self.fail(response.context["form"].errors)
        return User.objects.get(username="maryam")

    def test_form_explains_the_house_groups_and_leaves_out_wagtails(self):
        page = self.client.get("/admin/users/new/")
        for name, text in data.GROUP_HELP.items():
            self.assertContains(page, name)
            self.assertContains(page, text)
        offered = [g.name for g in page.context["form"].fields["groups"].queryset]
        self.assertEqual(offered, [name for name in data.GROUPS if name != data.MEMBERS_GROUP])
        self.assertContains(page, self.armoz.name)

    def test_every_group_except_members_has_an_explanation(self):
        self.assertEqual(set(data.GROUP_HELP), set(data.GROUPS) - {data.MEMBERS_GROUP})

    def test_colleague_gets_the_group_only(self):
        user = self.post(groups=[self.group[data.SECRETARIAT].pk])
        self.assertEqual([g.name for g in user.groups.all()], [data.SECRETARIAT])
        self.assertTrue(user.has_perm("wagtailadmin.access_admin"))
        self.assertTrue(user.check_password("Taft-2041-x"))

    def test_member_manager_is_set_in_one_step(self):
        user = self.post(managed_members=[self.armoz.pk])
        self.assertEqual(list(user.managed_members.all()), [self.armoz])
        self.assertEqual([g.name for g in user.groups.all()], [data.MEMBERS_GROUP])
        self.assertFalse(user.has_perm("wagtailadmin.access_admin"))

    def test_editing_keeps_what_the_form_does_not_show(self):
        """Saving a member manager with nothing changed must not take the members' group or the member away."""
        user = self.post(managed_members=[self.armoz.pk])
        url = f"/admin/users/edit/{user.pk}/"
        form = self.client.get(url).context["form"]
        self.assertEqual(form.initial["managed_members"], [self.armoz.pk])
        user = self.post(url, password1="", password2="", managed_members=[self.armoz.pk])
        self.assertEqual([g.name for g in user.groups.all()], [data.MEMBERS_GROUP])
        self.assertTrue(user.check_password("Taft-2041-x"))
        user = self.post(url, password1="", password2="")
        self.assertFalse(user.managed_members.exists())
        self.assertFalse(user.groups.exists(), "member-only documents are closed again with the member")

    def test_member_without_a_profile_can_be_kept_or_removed(self):
        user = User.objects.create_user("maryam", "maryam@example.org", "Taft-2041-x")
        members = self.group[data.MEMBERS_GROUP]
        user.groups.add(members)
        url = f"/admin/users/edit/{user.pk}/"
        self.assertIn(members, self.client.get(url).context["form"].fields["groups"].queryset)
        self.assertTrue(self.post(url, password1="", password2="", groups=[members.pk]).groups.exists())
        self.assertFalse(self.post(url, password1="", password2="").groups.exists())

    def test_wagtails_groups_and_new_groups_stay_available_when_used(self):
        user = User.objects.create_user("old", "old@example.org", "pw")
        user.groups.add(self.group["Editors"])
        Group.objects.create(name="گروه تازه")
        offered = [g.name for g in self.client.get("/admin/users/new/").context["form"].fields["groups"].queryset]
        self.assertIn("Editors", offered)
        self.assertIn("گروه تازه", offered)
        self.assertNotIn("Moderators", offered)

    def test_list_shows_roles(self):
        self.post(groups=[self.group[data.BOARD].pk], managed_members=[self.armoz.pk])
        User.objects.create_user("nobody", "nobody@example.org", "pw")
        page = self.client.get("/admin/users/")
        self.assertContains(page, "مدیر کل")
        self.assertContains(page, f"{data.BOARD}، عضو: {self.armoz.name}")
        self.assertContains(page, "بدون گروه")

    def test_own_account_can_be_edited(self):
        self.assertEqual(self.client.get(f"/admin/users/edit/{self.admin.pk}/").status_code, 200)

    def test_only_people_who_may_manage_users_see_the_form(self):
        user = User.objects.create_user("sec", "sec@example.org", "pw")
        user.groups.add(self.group[data.SECRETARIAT])
        self.client.force_login(user)
        self.assertNotEqual(self.client.get("/admin/users/new/").status_code, 200)
