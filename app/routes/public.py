import re
from flask import Blueprint, render_template, redirect, url_for, flash, abort
from markupsafe import Markup, escape
from app.forms.contacto import ContactoForm
from app.models import (Perfil, PerfilIdioma, Contacto, Formacion, Experiencia, Proyecto,
                        Capacitacion, Reconocimiento, ObjetivoAcademico, PerfilTecnologia,
                        Habilidad, ConocimientoTecnico, MensajeContacto)

public_bp = Blueprint("public", __name__)

# Habilidades/conocimientos/áreas guardan un `codigo` estable; la etiqueta visible
# se resuelve acá (solo español). Completá el diccionario con tus códigos.
ETIQUETAS = {
    # "trabajo_en_equipo": "Trabajo en equipo",
    # "desarrollo_web": "Desarrollo web",
}


@public_bp.app_template_filter("etiqueta")
def etiqueta(codigo):
    return ETIQUETAS.get(codigo, codigo.replace("_", " ").capitalize())


# --- RESALTADOR --------------------------------------------------------------------------
# Mi código de colores (el mismo que uso para resaltar la Biblia), adaptado al portfolio.
# En el panel se escribe, por ejemplo:  [amarillo]primer puesto[/amarillo]  o  [nota]Col 3:23[/nota]
RESALTADOS = {
    "dorado": "Fe",
    "naranja": "Dato",
    "amarillo": "Logro",
    "verde": "Fortaleza",
    "celeste": "Meta",
}
# [color]texto[/color]: el \1 obliga a que la etiqueta de cierre sea la misma que la de apertura.
# El ? de .+? hace que corte en el PRIMER cierre (si no, se comería varias marcas juntas).
_MARCA = re.compile(r"\[(dorado|naranja|amarillo|verde|celeste|nota)\](.+?)\[/\1\]", re.S)


@public_bp.app_template_filter("resaltar")
def resaltar(texto):
    """Convierte las marcas en HTML sin abrir un agujero XSS.

    1. Se escapa TODO el texto (un <script> escrito en el panel queda como texto inofensivo).
    2. Recién después se cambian las marcas [color]...[/color] por etiquetas que armamos nosotros.
    3. Markup() le avisa a Jinja que el resultado ya es seguro y no lo vuelva a escapar.
    """
    seguro = str(escape(texto or ""))

    def a_html(m):
        tipo, contenido = m.group(1), m.group(2)
        if tipo == "nota":
            return f'<span class="nota-margen">{contenido}</span>'
        return f'<mark class="resaltado {tipo}" title="{RESALTADOS[tipo]}">{contenido}</mark>'

    return Markup(_MARCA.sub(a_html, seguro))


@public_bp.app_template_filter("sin_marcas")
def sin_marcas(texto):
    """Quita las marcas (para lugares donde no van colores, como el <title> o un alt)."""
    return re.sub(r"\[nota\].+?\[/nota\]", "", re.sub(r"\[/?(dorado|naranja|amarillo|verde|celeste)\]", "", texto or ""), flags=re.S)


@public_bp.app_context_processor
def datos_resaltador():
    return {"RESALTADOS": RESALTADOS}


@public_bp.route("/")
def index():
    # Todo viaja a Jinja2 (for/if en los templates). Un solo perfil: el del propietario.
    perfil = Perfil.query.first()
    return render_template(
        "index.html",
        perfil=perfil,
        contactos=Contacto.visibles(),
        formaciones=Formacion.visibles(),
        experiencias=Experiencia.visibles(),
        proyectos=Proyecto.visibles(),
        capacitaciones=Capacitacion.visibles(),
        reconocimientos=Reconocimiento.visibles(),
        objetivos=ObjetivoAcademico.visibles(),
        tecnologias=PerfilTecnologia.visibles(),
        habilidades=Habilidad.visibles(),
        conocimientos=ConocimientoTecnico.visibles(),
        idiomas=PerfilIdioma.query.filter_by(id_perfil=perfil.id_perfil).all(),
        form_contacto=ContactoForm(),
    )


@public_bp.route("/contacto", methods=["POST"])
def contacto():
    form = ContactoForm()
    if form.validate_on_submit():
        MensajeContacto(nombre=form.nombre.data, email=form.email.data,
                        mensaje=form.mensaje.data).guardar()
        flash("¡Mensaje enviado! Gracias por escribirme.", "success")
    else:
        flash("Revisá los datos del formulario.", "danger")
    return redirect(url_for("public.index") + "#contacto")


@public_bp.route("/cv")
def descargar_cv():
    # Atajo /cv: redirige al PDF cargado en el perfil (ej. /static/docs/cv_mateo_felicia.pdf).
    # Los PDF viven dentro del repo (app/static/docs) porque el disco de Render se borra en cada deploy.
    perfil = Perfil.query.first()
    if perfil and perfil.cv_url:
        return redirect(perfil.cv_url)
    abort(404)
