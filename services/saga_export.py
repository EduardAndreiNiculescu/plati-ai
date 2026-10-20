"""
Export XML generic pentru contabilitate (SAGA sau echivalent) — „Troianul Contabil”.

IMPORTANT — de citit înainte de a livra asta unei contabile reale: SAGA C/SAGA Web
nu au o schemă XML/DBF publică unică, standard — fiecare instalare poate accepta
formate diferite de import (uneori DBF proprietar, alteori XML custom per contabilitate).
Structura de mai jos e un export GENERIC, cu denumiri de câmpuri uzuale în
contabilitatea românească (Furnizor, CUI, NrFactura, DataEmitere, Suma, TVA, Categorie),
NU o garanție de compatibilitate directă cu import-ul SAGA al unei firme anume.
Înainte de folosire în producție: cere-i contabilei exportul unei facturi-test din
SAGA ei, ca să vedem exact ce schemă/format așteaptă, și ajustăm această funcție
să genereze exact acel format.
"""
import xml.etree.ElementTree as ET
from datetime import date

from models import Invoice, TipFactura


def genereaza_xml_export(invoices: list[Invoice], luna: date) -> bytes:
    root = ET.Element("ExportFacturi", {"luna": luna.strftime("%Y-%m"), "sursa": "Plati-AI"})

    for invoice in invoices:
        doc = ET.SubElement(root, "Factura")
        ET.SubElement(doc, "TipFactura").text = (
            "Emisa" if invoice.tip_factura == TipFactura.EMISA else "Primita"
        )
        ET.SubElement(doc, "NrFactura").text = invoice.numar_factura
        ET.SubElement(doc, "DataEmitere").text = str(invoice.data_emitere)
        ET.SubElement(doc, "DataScadenta").text = str(invoice.data_scadenta or "")
        ET.SubElement(doc, "Partener").text = (
            invoice.nume_client if invoice.tip_factura == TipFactura.EMISA else invoice.nume_furnizor
        ) or ""
        ET.SubElement(doc, "CUIPartener").text = invoice.cui_furnizor or ""
        ET.SubElement(doc, "SumaTotala").text = f"{invoice.suma_totala:.2f}"
        ET.SubElement(doc, "TVA").text = f"{invoice.tva:.2f}"
        ET.SubElement(doc, "Moneda").text = invoice.moneda
        ET.SubElement(doc, "StatusPlata").text = invoice.status_plata.value
        ET.SubElement(doc, "CategorieCheltuiala").text = invoice.categorie_cheltuiala or ""

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
