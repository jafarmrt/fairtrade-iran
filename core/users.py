"""
The admin's user form and user list, for volunteers.

Wagtail's own form hides the groups in a second tab, as bare names, next to two
English groups the House does not use. Here everything is on one page: who the
person is, what they do (each group with one line on what it opens), which
member they look after in the member panel, and the "everything" switch last.
The list shows each person's groups. Used through core.apps.FtUsersAppConfig.
"""

from django import forms
from django.contrib.auth.models import Group
from django.db.models import Case, IntegerField, Value, When
from django.utils.functional import cached_property
from django.utils.html import format_html
from wagtail.admin.ui.tables import Column
from wagtail.users.forms import UserCreationForm, UserEditForm
from wagtail.users.views.users import IndexView, UserViewSet

from home.management.commands import seed_data as data
from members.models import Member

# Wagtail creates these two itself. Editors may write pages; Moderators may also publish without the
# board, which goes around the House's approval step. Offered only while somebody is in them.
WAGTAIL_GROUPS = ("Moderators", "Editors")


class GroupChoiceField(forms.ModelMultipleChoiceField):
    widget = forms.CheckboxSelectMultiple

    def label_from_instance(self, group):
        help_text = data.GROUP_HELP.get(group.name, "")
        if not help_text:
            return group.name
        return format_html('<span class="ft-choice"><strong>{}</strong> <span class="ft-choice__help">{}</span></span>',
                           group.name, help_text)


class MemberChoiceField(forms.ModelMultipleChoiceField):
    widget = forms.CheckboxSelectMultiple

    def label_from_instance(self, member):
        return member.name


def groups_to_offer(with_members_group=False):
    """The groups on the form, the House's own first and in the order of the governance document."""
    groups = Group.objects.exclude(name__in=WAGTAIL_GROUPS, user__isnull=True)
    if not with_members_group:  # it follows from «عضوی که این شخص اداره می‌کند»
        groups = groups.exclude(name=data.MEMBERS_GROUP)
    order = {name: n for n, name in enumerate(data.GROUPS)}
    ids = [g.pk for g in sorted(groups.distinct(), key=lambda g: (order.get(g.name, 99), g.name))]
    position = Case(*[When(pk=pk, then=Value(n)) for n, pk in enumerate(ids)], default=Value(99),
                    output_field=IntegerField())
    return Group.objects.filter(pk__in=ids).order_by(position)


class RolesMixin(forms.Form):
    """Groups with explanations, and the member the person looks after."""

    groups = GroupChoiceField(
        queryset=Group.objects.none(), required=False, label="کار این شخص در پنل مدیریت",
        help_text="هر کس را که همکار خانه است در گروه کارش بگذارید. یک نفر می‌تواند در چند گروه باشد. "
                  "اگر هیچ‌کدام را انتخاب نکنید، وارد پنل مدیریت نمی‌شود.")
    managed_members = MemberChoiceField(
        queryset=Member.objects.none(), required=False, label="عضوی که این شخص اداره می‌کند",
        help_text="برای تولیدکنندگان و نهادهای عضو: این شخص پروفایل و محصولات همان عضو را در «پنل اعضا»ی سایت "
                  "ویرایش می‌کند و خودکار در گروه «اعضا» قرار می‌گیرد. برای همکاران خانه خالی بگذارید.")

    def setup_roles(self):
        in_members_group = bool(self.instance.pk) and self.instance.groups.filter(name=data.MEMBERS_GROUP).exists()
        self.had_member = bool(self.instance.pk) and self.instance.managed_members.exists()
        # Somebody in the members' group without a member (e.g. an individual supporter): show the group,
        # so it can be taken away.
        self.fields["groups"].queryset = groups_to_offer(in_members_group and not self.had_member)
        self.fields["managed_members"].queryset = Member.objects.order_by("name")
        if self.instance.pk:
            self.initial["managed_members"] = list(self.instance.managed_members.values_list("pk", flat=True))
        if "is_superuser" in self.fields:
            self.fields["is_superuser"].help_text = (
                "فقط برای مسئول فنی. مدیر کل همه‌چیز، حتی شکایت‌های محرمانه، را می‌بیند و به گروه نیازی ندارد.")

    def _save_m2m(self):
        super()._save_m2m()
        members = self.cleaned_data["managed_members"]
        self.instance.managed_members.set(members)
        # The members' group (member-only documents) comes and goes with the member. A newly chosen member
        # adds it through memberpanel.signals; one that was there already needs it put back after groups were set.
        if members:
            self.instance.groups.add(*Group.objects.filter(name=data.MEMBERS_GROUP))


class FtUserCreationForm(RolesMixin, UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_roles()


class FtUserEditForm(RolesMixin, UserEditForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_roles()


def roles_of(user):
    """What the list shows under «نقش»."""
    if user.is_superuser:
        return "مدیر کل"
    names = [g.name for g in user.groups.all()]
    members = [m.name for m in user.managed_members.all()]
    if members:
        names = [n for n in names if n != data.MEMBERS_GROUP] + ["عضو: " + "، ".join(members)]
    return "، ".join(names) or "بدون گروه"


class FtIndexView(IndexView):
    @cached_property
    def columns(self):
        role = Column("roles", accessor=roles_of, label="نقش", sort_key="is_superuser", classname="level", width="22%")
        return [role if column.name == "is_superuser" else column for column in super().columns]

    def get_base_queryset(self):
        return super().get_base_queryset().prefetch_related("groups", "managed_members")


class FtUserViewSet(UserViewSet):
    index_view_class = FtIndexView

    def get_form_class(self, for_update=False):
        return FtUserEditForm if for_update else FtUserCreationForm
