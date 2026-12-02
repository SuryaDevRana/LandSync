from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_AUDITOR, ROLE_DISTRICT_OFFICER, ROLE_FINANCE_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, ROLE_VERIFICATION_OFFICER, has_any_role

from .forms import VaultDocumentForm, scoped_document_links
from .models import VaultDocument


def _documents_for(user):
    queryset = VaultDocument.objects.select_related("project", "parcel", "landowner", "acquisition_case", "uploaded_by")
    if has_any_role(user, "CITIZEN") and not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR):
        return queryset.filter(landowner__user=user)
    links = scoped_document_links(user)
    visible_link = (
        Q(project__in=links["project"])
        | Q(parcel__in=links["parcel"])
        | Q(landowner__in=links["landowner"])
        | Q(acquisition_case__in=links["acquisition_case"])
    )
    links_in_scope = (
        (Q(project__isnull=True) | Q(project__in=links["project"]))
        & (Q(parcel__isnull=True) | Q(parcel__in=links["parcel"]))
        & (Q(landowner__isnull=True) | Q(landowner__in=links["landowner"]))
        & (Q(acquisition_case__isnull=True) | Q(acquisition_case__in=links["acquisition_case"]))
    )
    return queryset.filter(visible_link, links_in_scope).distinct()


@login_required
def document_list(request):
    docs = _documents_for(request.user)
    if request.GET.get("status"):
        docs = docs.filter(status=request.GET["status"])
    return render(request, "document_vault/list.html", {"documents": Paginator(docs, 15).get_page(request.GET.get("page")), "title": "Document vault", "subtitle": "Secure, record-linked evidence"})


@login_required
def document_upload(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER, ROLE_VERIFICATION_OFFICER, ROLE_FINANCE_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = VaultDocumentForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        document = form.save(commit=False)
        document.uploaded_by = request.user
        document.save()
        record_event(request=request, action=AuditLog.Action.UPLOAD, instance=document)
        messages.success(request, "Document uploaded to the secure vault.")
        return redirect("document_vault:list")
    return render(request, "crud/form.html", {"form": form, "title": "Upload document", "subtitle": "Files are validated and require record linkage", "cancel_url": "document_vault:list"})


@login_required
def document_download(request, pk):
    document = get_object_or_404(_documents_for(request.user), pk=pk)
    if not document.file:
        raise Http404
    record_event(request=request, action=AuditLog.Action.DOWNLOAD, instance=document)
    return FileResponse(document.file.open("rb"), as_attachment=True, filename=document.file.name.rsplit("/", 1)[-1])
