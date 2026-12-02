from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse


class ProfileAccessTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="profile-user",
            password="secure-test-pass-123",
        )
        self.user.landsync_profile.assigned_state = "Assigned State"
        self.user.landsync_profile.assigned_district = "Assigned District"
        self.user.landsync_profile.save()
        self.client.force_login(self.user)

    def test_profile_cannot_change_geographic_assignment(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Profile",
                "last_name": "User",
                "email": "profile@example.test",
                "phone_number": "1234567890",
                "preferred_notification_channel": "in_app",
                "assigned_state": "Other State",
                "assigned_district": "Other District",
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.landsync_profile.refresh_from_db()
        self.assertEqual(self.user.landsync_profile.assigned_state, "Assigned State")
        self.assertEqual(self.user.landsync_profile.assigned_district, "Assigned District")


class UserManagementTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="platform-admin",
            email="admin@example.test",
            password="secure-test-pass-123",
        )
        self.account = get_user_model().objects.create_user(
            username="managed-user",
            email="managed@example.test",
            password="secure-test-pass-123",
        )

    def test_admin_can_filter_and_edit_account_roles_and_assignment(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("accounts:user_list"), {"q": "managed", "status": "active"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "managed-user")
        self.assertEqual(
            [account.username for account in response.context["users"].object_list],
            ["managed-user"],
        )
        self.assertContains(response, "Users &amp; Roles")

        response = self.client.post(
            reverse("accounts:user_edit", args=[self.account.pk]),
            {
                "username": "managed-user",
                "first_name": "Managed",
                "last_name": "Officer",
                "email": "managed@example.test",
                "is_active": "on",
                "roles": ["STATE_OFFICER"],
                "assigned_state": "Example State",
                "assigned_district": "Example District",
            },
        )

        self.assertRedirects(response, reverse("accounts:user_list"))
        self.account.refresh_from_db()
        self.assertEqual(list(self.account.groups.values_list("name", flat=True)), ["STATE_OFFICER"])
        self.assertEqual(self.account.landsync_profile.assigned_state, "Example State")
        self.assertEqual(self.account.landsync_profile.assigned_district, "Example District")
        self.assertTrue(Group.objects.filter(name="STATE_OFFICER").exists())

    def test_non_admin_cannot_access_user_management(self):
        self.client.force_login(self.account)

        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:user_edit", args=[self.admin.pk])).status_code, 403)
        dashboard = self.client.get(reverse("dashboard:overview"))

        self.assertNotContains(dashboard, "Users &amp; Roles")
        self.assertNotContains(dashboard, "Administration")
