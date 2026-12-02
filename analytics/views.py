import csv
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from core.permissions import ROLE_AUDITOR, ROLE_NATIONAL_ADMIN, ROLE_SUPER_ADMIN, has_any_role

from .services import decision_support_data


@login_required
def decision_support(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR, "STATE_OFFICER", "DISTRICT_OFFICER"):
        return render(request, "errors/forbidden.html", status=403)
    return render(request, "analytics/decision_support.html", decision_support_data(request.user))


def _risk_rows(user=None):
    data = decision_support_data(user)
    return [[item["case"].case_id, item["case"].project.project_id, item["score"], item["category"], "; ".join(text for _, text in item["factors"]) or "No elevated factors"] for item in data["risks"]]


def _xlsx(headers, rows):
    def escape(value):
        return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    all_rows = [headers] + rows
    xml_rows = []
    for row_number, row in enumerate(all_rows, 1):
        cells = "".join(f'<c r="{chr(65 + index)}{row_number}" t="inlineStr"><is><t>{escape(value)}</t></is></c>' for index, value in enumerate(row))
        xml_rows.append(f'<row r="{row_number}">{cells}</row>')
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        archive.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/workbook.xml", '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Risk report" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(xml_rows) + "</sheetData></worksheet>")
    return buffer.getvalue()


@login_required
def risk_report(request, output="csv"):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR):
        return render(request, "errors/forbidden.html", status=403)
    headers = ["Case ID", "Project", "Risk score", "Category", "Contributing factors"]
    rows = _risk_rows(request.user)
    stamp = timezone.localdate().isoformat()
    if output == "xlsx":
        response = HttpResponse(_xlsx(headers, rows), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="landsync-risk-report-{stamp}.xlsx"'
        return response
    if output == "pdf":
        try:
            from weasyprint import HTML
        except ImportError:
            return render(request, "analytics/pdf_unavailable.html", status=503)
        content = render(request, "analytics/report_print.html", {"headers": headers, "rows": rows, "generated": stamp}).content.decode()
        response = HttpResponse(HTML(string=content).write_pdf(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="landsync-risk-report-{stamp}.pdf"'
        return response
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="landsync-risk-report-{stamp}.csv"'
    writer = csv.writer(response)
    writer.writerow(headers)
    writer.writerows(rows)
    return response
