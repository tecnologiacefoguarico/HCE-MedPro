#!/usr/bin/env python3
"""Script temporal para reparar reportes.py"""

filepath = '/app/app/routers/reportes.py'
with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: Replace old antecedentes_familiares_cancer reference in HTML block
old_ant = (
    "        {f'<div class=\"field\" style=\"margin-top:8px\">"
    "<span class=\"label\">Antecedentes familiares c\u00e1ncer</span>"
    "<span class=\"value\">' + detalle.antecedentes_familiares_cancer + "
    "'</span></div>' if detalle.antecedentes_familiares_cancer else ''}\n"
    "    </section>\n"
    "    \"\"\""
)

new_ant = (
    "        <div style=\"margin-top:12px\">\n"
    "            <strong style=\"font-size:9pt;color:#7c3aed\">ANTECEDENTES FAMILIARES ONCOL\u00d3GICOS</strong>\n"
    "            <div class=\"grid-2\" style=\"margin-top:6px\">\n"
    "                <div class=\"field\">\n"
    "                    <span class=\"label\">C\u00e1ncer de mama (1.\u00ba y 2.\u00ba grado)</span>\n"
    "                    <span class=\"value\">{si_no(getattr(detalle, 'cancer_mama_familiar', None))}</span>\n"
    "                    {f'<div style=\"font-size:9pt;margin-top:2px\"><em>Parentesco/Edad: "
    "{detalle.parentesco_edad_cancer_mama}</em></div>' if getattr(detalle, 'parentesco_edad_cancer_mama', None) else ''}\n"
    "                </div>\n"
    "                <div class=\"field\">\n"
    "                    <span class=\"label\">C\u00e1ncer de ovario, p\u00e1ncreas o pr\u00f3stata</span>\n"
    "                    <span class=\"value\">{si_no(getattr(detalle, 'cancer_ovario_pancreas_prostata_familiar', None))}</span>\n"
    "                </div>\n"
    "            </div>\n"
    "        </div>\n"
    "    </section>\n"
    "    \"\"\""
)

if old_ant in content:
    content = content.replace(old_ant, new_ant)
    print("SUCCESS: antecedentes_html block updated")
else:
    idx = content.find('antecedentes_familiares_cancer')
    if idx >= 0:
        print(f"SEARCHING: found reference at index {idx}")
        print(repr(content[idx-100:idx+200]))
    else:
        print("NOT FOUND: antecedentes_familiares_cancer not in file")

# Write back
with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)

print("File written.")

# Verify
with open(filepath, 'r', encoding='utf-8') as f:
    new_content = f.read()

if 'antecedentes_familiares_cancer' in new_content:
    print("WARNING: antecedentes_familiares_cancer still present!")
else:
    print("CLEAN: antecedentes_familiares_cancer removed from reportes.py")

if 'cancer_mama_familiar' in new_content:
    print("OK: cancer_mama_familiar found in reportes.py")
