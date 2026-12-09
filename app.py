import streamlit as st
import pandas as pd
from datetime import date
from io import BytesIO
from PIL import Image as PilImage
import os

# Importaciones de ReportLab (PDF)
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.lib import colors

# --- 1. CONFIGURACIÓN Y PERSISTENCIA ---
st.set_page_config(page_title="Generador de Reportes", page_icon="🔧", layout="wide")

# Inicialización de estados
claves_estado = ['pdf_es', 'txt_es']
for key in claves_estado:
    if key not in st.session_state:
        st.session_state[key] = None

# --- 2. CARGA DE DATOS ---
@st.cache_data
def cargar_datos_servicios():
    if os.path.exists("servicios.csv"):
        for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
            try:
                df = pd.read_csv("servicios.csv", dtype=str, encoding=encoding, sep=None, engine='python')
                df.columns = df.columns.str.strip()
                nombres_clave = {'Serie/Artículo': 'Serie', 'Fec. Fac. Min': 'Fec_Fac_Min', 'Fac. Min': 'Fac_Min'}
                df = df.rename(columns=nombres_clave)
                return df
            except Exception:
                continue
    return pd.DataFrame(columns=['Orden', 'Cliente', 'Serie', 'Producto', 'Fec_Fac_Min', 'Fac_Min'])

df_db = cargar_datos_servicios()

# --- CONSTANTES ---
LISTA_TECNICOS = [
    "Tec. Xavier Ramón", "Tec. Juan Diego Quezada", "Tec. Javier Quiguango",
    "Tec. Wilson Quiguango", "Tec. Carlos Jama", "Tec. Manuel Vera",
    "Tec. Juan Farez", "Tec. Santiago Farez", "Tec.Ronald Paladinez", "Tec. Saul Vite",
    "Tec. Miguel Meza", "Tec German Tenemaza", "CISTRONIC", "Taller Externo", "Tec. Jorge Pintado"
]
LISTA_REALIZADORES = [
    "Ing. Henry Beltran", "Ing. Pablo Lopez", "Ing. Christian Calle",
    "Ing. Guillermo Ortiz", "Ing. Adrian Aguilar", "Ing. John Juela"
]
OPCIONES_REPORTE = ["FUERA DE GARANTIA", "INFORME TECNICO", "RECLAMO AL PROVEEDOR"]

TEXTOS_CONCLUSIONES = {
    "FUERA DE GARANTIA": "Tras la evaluación técnica, se determina que la falla presentada no responde a defectos de fabricación ni de materiales, sino a factores externos o condiciones de operación inadecuadas. En consecuencia, el equipo queda excluido de la cobertura de garantía.",
    "INFORME TECNICO": "De acuerdo con la evaluación realizada, el equipo no presenta fallas y funciona correctamente según las indicaciones del fabricante, entregándose en óptimas condiciones de operación.",
    "RECLAMO AL PROVEEDOR": "Tras la evaluación técnica efectuada, se confirma que el daño identificado responde a un defecto de manufactura. Por lo tanto, se solicita su colaboración para proceder con la gestión de reclamo al proveedor."
}

# Plantillas de Observaciones
PLANTILLAS_OBSERVACIONES = {
    "Personalizado (Por defecto)": "Luego de la revisión del artículo se observa lo siguiente: ",
    "Negación - Humedad interna": "Luego de realizar la revisión física e interna del artículo, se constató el ingreso y acumulación de humedad que compromete directamente a la tarjeta electrónica, los integrados COF y el cable flex. Como consecuencia directa de esta exposición a la humedad, los componentes afectados presentan signos evidentes de sulfatación y corrosión en sus pistas y puntos de soldadura.",
    "Negación - Ingreso de insectos": "Tras la inspección técnica del artículo, se evidenció el ingreso y alojamiento de insectos en el interior del chasis. Debido a que sus residuos biológicos son corrosivos, el contacto directo con las tarjetas electrónicas provocó procesos de sulfatación y microcortocircuitos que comprometen la integridad de los circuitos y componentes.",
    "Negación - Golpe o rotura de pantalla": "Luego de realizar la revisión física del equipo, se constató la presencia de un impacto directo y fractura en el panel de visualización. Dado que este tipo de daño mecánico responde a factores externos, golpes o manipulación indebida y no a defectos de fabricación, el artículo queda fuera de los términos de cobertura de garantía.",
    "Negación - Problemas eléctricos": "De acuerdo con el diagnóstico técnico efectuado, el daño identificado en los componentes internos fue ocasionado por irregularidades en el suministro eléctrico externo, tales como picos de tensión, conexiones deficientes o falta de sistema de puesta a tierra. En virtud de que la garantía del fabricante aplica únicamente a fallas de manufactura y no contempla daños por factores externos de instalación, la presente solicitud no procede bajo cobertura de garantía.",
    "Negación - Uso sin aceite": "Tras la inspección técnica del artículo, se evidenció que el equipo operó sin lubricante o con un nivel de aceite por debajo del mínimo requerido por el fabricante. La ausencia de una película lubricante adecuada provocó fricción directa, sobrecalentamiento y desgaste severo en los componentes mecánicos internos. Al tratarse de una omisión en el mantenimiento y operación adecuada del equipo, la avería queda excluida de la cobertura de garantía."
}

if "obs_text" not in st.session_state:
    st.session_state.obs_text = PLANTILLAS_OBSERVACIONES["Personalizado (Por defecto)"]

def actualizar_observacion():
    seleccion = st.session_state.sel_plantilla_obs
    st.session_state.obs_text = PLANTILLAS_OBSERVACIONES[seleccion]

# Títulos y etiquetas dinámicas según el tipo de reporte seleccionado
def obtener_titulos_por_tipo(tipo_rep):
    tipo_upper = tipo_rep.upper()
    if "GARANTIA" in tipo_upper:
        return "INFORME FUERA DE GARANTIA"
    elif "TECNICO" in tipo_upper:
        return "INFORME TECNICO"
    elif "PROVEEDOR" in tipo_upper:
        return "RECLAMO AL PROVEEDOR"
    return tipo_rep

LBL = {
    "orden": "Orden", "fac": "Factura", "cliente": "Cliente",
    "fec_fac": "Fecha factura", "prod": "Articulo", "serie": "Serie", "realizador": "Realizado por",
    "fec_rep": "Fecha reclamo", "revisador": "Revisado por", "evidencia": "EVIDENCIA DE IMÁGENES",
    "figura": "Figura", "marca": "Marca", "modelo": "Modelo", "repuesto": "Repuesto",
    "codigo": "Código", "cantidad": "Cantidad", "reporte": "Reporte"
}

# --- 3. FUNCIONES DE GENERACIÓN ---
def agregar_marca_agua(canvas, doc):
    watermark_file = "watermark.png"
    if os.path.exists(watermark_file):
        try:
            canvas.saveState()
            canvas.setFillAlpha(0.12)
            canvas.drawImage(
                watermark_file,
                0,
                0,
                width=canvas._pagesize[0],
                height=canvas._pagesize[1],
                mask='auto',
                preserveAspectRatio=True,
                anchor='c'
            )
            canvas.restoreState()
        except Exception:
            pass

def construir_hoja_proforma(proforma_data):
    """Genera los elementos de ReportLab para la hoja de PROFORMA estilo MOTSUR."""
    elementos = []
    azul_oscuro = colors.HexColor("#1f4e78")
    azul_claro = colors.HexColor("#edf2f7")
    borde_gris = colors.HexColor("#cbd5e1")
    rojo_motsur = colors.HexColor("#c00000")

    est_motsur = ParagraphStyle('MOTSUR', fontSize=13, fontName='Helvetica-Bold', textColor=colors.white, alignment=1)
    est_prof_tit = ParagraphStyle('PROFTIT', fontSize=20, fontName='Helvetica-Bold', textColor=azul_oscuro, alignment=2)
    est_lbl = ParagraphStyle('PLBL', fontSize=8.5, fontName='Helvetica-Bold', textColor=azul_oscuro, leading=11)
    est_val = ParagraphStyle('PVAL', fontSize=8.5, fontName='Helvetica', textColor=colors.black, leading=11)
    est_th = ParagraphStyle('PTH', fontSize=8.5, fontName='Helvetica-Bold', textColor=colors.white, alignment=1)
    est_td_c = ParagraphStyle('PTDC', fontSize=8.5, fontName='Helvetica', textColor=colors.black, alignment=1)
    est_td_l = ParagraphStyle('PTDL', fontSize=8.5, fontName='Helvetica', textColor=colors.black, alignment=0)
    est_td_r = ParagraphStyle('PTDR', fontSize=8.5, fontName='Helvetica', textColor=colors.black, alignment=2)
    est_nota = ParagraphStyle('PNOTA', fontSize=7.5, fontName='Helvetica', textColor=colors.HexColor("#334155"), leading=10)
    est_tot_lbl = ParagraphStyle('PTOTL', fontSize=9, fontName='Helvetica-Bold', textColor=rojo_motsur)
    est_tot_val = ParagraphStyle('PTOTV', fontSize=9.5, fontName='Helvetica-Bold', textColor=rojo_motsur, alignment=2)

    # Cabecera superior: cuadro rojo MOTSUR + título PROFORMA
    badge_motsur = Table([[Paragraph("MOTSUR", est_motsur)]], colWidths=[1.45 * inch], rowHeights=[0.34 * inch])
    badge_motsur.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), rojo_motsur),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))

    cab_top = Table(
        [[badge_motsur, Paragraph("PROFORMA", est_prof_tit)]],
        colWidths=[2.0 * inch, 5.5 * inch]
    )
    cab_top.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, azul_oscuro),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
    ]))
    elementos.append(cab_top)
    elementos.append(Spacer(1, 14))

    # Bloque de datos generales de la proforma
    fecha_str = proforma_data['fecha'].strftime("%d/%m/%Y") if hasattr(proforma_data['fecha'], 'strftime') else str(proforma_data['fecha'])
    datos_grid = [
        [
            Paragraph("CLIENTE:", est_lbl),
            Paragraph(str(proforma_data['cliente']), est_val),
            Paragraph("FECHA:", est_lbl),
            Paragraph(fecha_str, est_val),
        ],
        [
            Paragraph("TELÉFONO:", est_lbl),
            Paragraph(str(proforma_data['telefono']), est_val),
            Paragraph("ORDEN:", est_lbl),
            Paragraph(str(proforma_data['orden']), est_val),
        ],
        [
            Paragraph("RESPONSABLE:", est_lbl),
            Paragraph(str(proforma_data['responsable']), est_val),
            "",
            "",
        ],
    ]

    t_meta = Table(datos_grid, colWidths=[1.35 * inch, 2.75 * inch, 0.9 * inch, 2.5 * inch])
    t_meta.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, borde_gris),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, borde_gris),
        ('BACKGROUND', (0, 0), (0, -1), azul_claro),
        ('BACKGROUND', (2, 0), (2, 1), azul_claro),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('SPAN', (1, 2), (3, 2)),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    elementos.append(t_meta)
    elementos.append(Spacer(1, 16))

    # Tabla de detalle de ítems
    encabezados = [
        Paragraph("CÓDIGO", est_th),
        Paragraph("DESCRIPCIÓN", est_th),
        Paragraph("CANTIDAD", est_th),
        Paragraph("PRECIO SIN IVA", est_th),
        Paragraph("TOTAL", est_th),
    ]
    filas_items = [encabezados]
    total_general = 0.0

    for item in proforma_data['items']:
        cant = float(item['cantidad'])
        precio = float(item['precio_sin_iva'])
        subtotal = cant * precio
        total_general += subtotal

        cant_txt = f"{cant:,.3f} UN".replace(",", " ").replace(".", ",") if not cant.is_integer() else f"{int(cant)},000 UN"
        filas_items.append([
            Paragraph(str(item['codigo']), est_td_c),
            Paragraph(str(item['descripcion']), est_td_l),
            Paragraph(cant_txt, est_td_c),
            Paragraph(f"${precio:,.2f}", est_td_r),
            Paragraph(f"${subtotal:,.2f}", est_td_r),
        ])

    t_items = Table(
        filas_items,
        colWidths=[1.15 * inch, 2.95 * inch, 1.15 * inch, 1.15 * inch, 1.1 * inch]
    )
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), azul_oscuro),
        ('BOX', (0, 0), (-1, -1), 0.75, borde_gris),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, borde_gris),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    elementos.append(t_items)
    elementos.append(Spacer(1, 16))

    # Pie: Nota a la izquierda + Cuadro TOTAL SIN IVA a la derecha
    nota_texto = Paragraph(
        "NOTA: PRECIOS SUJETOS A CAMBIOS.<br/>* TODOS LOS PRECIOS SE PRESENTAN SIN IVA (VALOR NETO SAP).",
        est_nota
    )
    caja_total = Table(
        [[Paragraph("TOTAL SIN IVA:", est_tot_lbl), Paragraph(f"${total_general:,.2f}", est_tot_val)]],
        colWidths=[1.45 * inch, 1.25 * inch]
    )
    caja_total.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1.0, azul_oscuro),
        ('BACKGROUND', (0, 0), (-1, -1), azul_claro),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))

    fila_pie = Table([[nota_texto, caja_total]], colWidths=[4.8 * inch, 2.7 * inch])
    fila_pie.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
    ]))
    elementos.append(fila_pie)

    return elementos

def generar_pdf(datos, secciones_activas, lista_imgs, proforma_data=None):
    l = LBL
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.4 * inch,
        bottomMargin=0.4 * inch,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch
    )
    color_azul = colors.HexColor("#0056b3")
    
    est_titulo = ParagraphStyle('T', fontSize=16, alignment=1, fontName='Helvetica-Bold', textColor=color_azul)
    est_sec = ParagraphStyle('S', fontSize=10, fontName='Helvetica-Bold', textColor=colors.white, backColor=color_azul, borderPadding=2, spaceBefore=8)
    est_txt = ParagraphStyle('TXT', fontSize=9, fontName='Helvetica', leading=11)
    est_firma = ParagraphStyle('F', fontSize=10, fontName='Helvetica-Bold', alignment=1)
    est_fig = ParagraphStyle('FIG', fontSize=10, fontName='Helvetica-Bold', alignment=1, spaceBefore=4)
    
    story = []

    # Cabecera (Logos)
    logo_izq_path = "logo.png"
    logo_der_path = "logo_derecho.png"
    col_izq = []
    col_der = []

    if os.path.exists(logo_izq_path):
        col_izq.append(RLImage(logo_izq_path, width=1.4 * inch, height=0.55 * inch))

    if os.path.exists(logo_der_path):
        img_der = RLImage(logo_der_path, width=1.4 * inch, height=0.55 * inch)
        img_der.hAlign = 'RIGHT'
        col_der.append(img_der)

    if col_izq or col_der:
        header_table = Table([[col_izq, col_der]], colWidths=[3.7 * inch, 3.7 * inch])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT')
        ]))
        story.append(header_table)
    
    story.append(Spacer(1, 10))
    
    # Título dinámico basado en la opción seleccionada
    titulo_principal = obtener_titulos_por_tipo(datos['tipo_reporte_original'])
    story.append(Paragraph(titulo_principal, est_titulo))
    story.append(Spacer(1, 15))
    
    fac_txt = "STOCK" if str(datos['factura']).strip() in ["0", "nan", ""] else datos['factura']
    es_reclamo = "RECLAMO AL PROVEEDOR" in str(datos['tipo_reporte_original']).upper()
    
    if es_reclamo:
        rep_txt = f"<font color='red'>{datos['tipo_reporte']}</font>"
        info = [
            [Paragraph(f"<b>{l['orden']}:</b>", est_txt), Paragraph(f"{datos['orden']}", est_txt), Paragraph(f"<b>{l['fec_rep']}:</b>", est_txt), Paragraph(f"{datos['fecha_reporte']}", est_txt)],
            [Paragraph(f"<b>{l['cliente']}:</b>", est_txt), Paragraph(f"{datos['cliente']}", est_txt), Paragraph(f"<b>{l['prod']}:</b>", est_txt), Paragraph(f"{datos['producto']}", est_txt)],
            [Paragraph(f"<b>{l['fac']}:</b>", est_txt), Paragraph(f"{fac_txt}", est_txt), Paragraph(f"<b>{l['marca']}:</b>", est_txt), Paragraph(f"{datos['marca']}", est_txt)],
            [Paragraph(f"<b>{l['fec_fac']}:</b>", est_txt), Paragraph(f"{datos['fecha_factura']}", est_txt), Paragraph(f"<b>{l['modelo']}:</b>", est_txt), Paragraph(f"{datos['modelo']}", est_txt)],
            [Paragraph(f"<b>{l['repuesto']}:</b>", est_txt), Paragraph(f"{datos['repuesto']}", est_txt), Paragraph(f"<b>{l['codigo']}:</b>", est_txt), Paragraph(f"{datos['codigo']}", est_txt)],
            [Paragraph(f"<b>{l['cantidad']}:</b>", est_txt), Paragraph(f"{datos['cantidad']}", est_txt), Paragraph(f"<b>{l['reporte']}:</b>", est_txt), Paragraph(rep_txt, est_txt)]
        ]
        t = Table(info, colWidths=[1.1 * inch, 2.6 * inch, 1.1 * inch, 2.6 * inch])
    else:
        info = [
            [Paragraph(f"<b>{l['orden']}:</b> {datos['orden']}", est_txt), Paragraph(f"<b>{l['fac']}:</b> {fac_txt}", est_txt)],
            [Paragraph(f"<b>{l['cliente']}:</b> {datos['cliente']}", est_txt), Paragraph(f"<b>{l['fec_fac']}:</b> {datos['fecha_factura']}", est_txt)],
            [Paragraph(f"<b>{l['prod']}:</b> {datos['producto']}", est_txt), Paragraph(f"<b>{l['serie']}:</b> {datos['serie']}", est_txt)],
            [Paragraph(f"<b>{l['realizador']}:</b> {datos['realizador']}", est_txt), Paragraph(f"<b>{l['fec_rep']}:</b> {datos['fecha_reporte']}", est_txt)]
        ]
        t = Table(info, colWidths=[3.7 * inch, 3.7 * inch])
        
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
    ]))
    story.append(t)
    story.append(Spacer(1, 10))

    # Secciones Dinámicas
    for tit, cont in secciones_activas:
        story.append(Paragraph(tit, est_sec))
        story.append(Paragraph(cont.replace('\n', '<br/>'), est_txt))
        story.append(Spacer(1, 5))

    # Imágenes
    if lista_imgs:
        story.append(Paragraph(l['evidencia'], est_sec))
        story.append(Spacer(1, 10))
        datos_cuadricula = []
        fila_actual = []
        
        for idx, i in enumerate(lista_imgs):
            try:
                img_stream = BytesIO(i['imagen_raw'])
                img_obj = RLImage(img_stream, width=3.4 * inch, height=2.2 * inch)
                celda = [img_obj, Spacer(1, 4), Paragraph(f"{l['figura']} {idx+1}. {i['descripcion']}", est_fig)]
                fila_actual.append(celda)
                if len(fila_actual) == 2:
                    datos_cuadricula.append(fila_actual)
                    fila_actual = []
            except Exception:
                fila_actual.append([Paragraph(f"Error imagen {idx+1}", est_txt)])
                
        if fila_actual:
            fila_actual.append("")
            datos_cuadricula.append(fila_actual)
            
        if datos_cuadricula:
            t_grid = Table(datos_cuadricula, colWidths=[3.7 * inch, 3.7 * inch])
            t_grid.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('PADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(t_grid)

    story.append(Spacer(1, 60))
    t_firmas = Table([
        [Paragraph(f"{l['realizador']}:", est_firma), Paragraph(f"{l['revisador']}:", est_firma)], 
        [Paragraph(datos['realizador'], est_firma), Paragraph(datos['tecnico'], est_firma)]
    ], colWidths=[3.7 * inch, 3.7 * inch])
    story.append(t_firmas)

    # --- HOJA ADICIONAL DE COTIZACIÓN / PROFORMA ---
    if proforma_data and proforma_data.get("activa"):
        story.append(PageBreak())
        story.extend(construir_hoja_proforma(proforma_data))
    
    doc.build(story, onFirstPage=agregar_marca_agua, onLaterPages=agregar_marca_agua)
    buffer.seek(0)
    return buffer.read()

def generar_txt_contenido(datos, secciones_activas, proforma_data=None):
    l = LBL
    titulo_txt = obtener_titulos_por_tipo(datos['tipo_reporte_original'])
    fac_txt = "STOCK" if str(datos['factura']).strip() in ["0", "nan", ""] else datos['factura']
    
    txt = f"{titulo_txt}\n" + "=" * 30 + "\n\n"
    txt += f"{l['cliente']}: {datos['cliente']}\n"
    txt += f"{l['fac']}: {fac_txt}\n"
    txt += f"{l['fec_fac']}: {datos['fecha_factura']}\n"
    txt += f"{l['orden']}: {datos['orden']}\n"
    txt += f"{l['prod']}: {datos['producto']}\n"
    
    if "RECLAMO AL PROVEEDOR" in str(datos['tipo_reporte_original']).upper():
        txt += f"{l['marca']}: {datos['marca']}\n"
        txt += f"{l['modelo']}: {datos['modelo']}\n"
        txt += f"{l['repuesto']}: {datos['repuesto']}\n"
        txt += f"{l['codigo']}: {datos['codigo']}\n"
        txt += f"{l['cantidad']}: {datos['cantidad']}\n"
    else:
        txt += f"{l['serie']}: {datos['serie']}\n"

    txt += f"{l['revisador']}: {datos['tecnico']}\n\n"
    txt += f"TIPO DE REPORTE: {datos['tipo_reporte']}\n\n"
    
    for tit, cont in secciones_activas:
        txt += f"--- {tit} ---\n{cont}\n\n"

    if proforma_data and proforma_data.get("activa"):
        fecha_str = proforma_data['fecha'].strftime("%d/%m/%Y") if hasattr(proforma_data['fecha'], 'strftime') else str(proforma_data['fecha'])
        txt += "--- COTIZACIÓN / PROFORMA ---\n"
        txt += f"Solicitante / Cliente: {proforma_data['cliente']}\n"
        txt += f"Fecha: {fecha_str}\n"
        txt += f"Teléfono: {proforma_data['telefono']}\n"
        txt += f"Orden #: {proforma_data['orden']}\n"
        txt += f"Responsable: {proforma_data['responsable']}\n"
        total_prof = 0.0
        for item in proforma_data['items']:
            sub = float(item['cantidad']) * float(item['precio_sin_iva'])
            total_prof += sub
            txt += f"- [{item['codigo
