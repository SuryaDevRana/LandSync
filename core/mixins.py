from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from .permissions import has_any_role


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    allowed_roles = ()

    def test_func(self):
        return has_any_role(self.request.user, *self.allowed_roles)

