# String Art Generator

Generador de arte con hilo y clavos (*string art*) a partir de una imagen. Calcula la secuencia de líneas que mejor reproduce la imagen objetivo usando un algoritmo voraz (*greedy*) y simula el resultado acumulando líneas con opacidad baja, como si fueran hilos reales.

## Captura

![Simulación](Capture.PNG)

## Cómo funciona

1. **Preprocesado**: la imagen se recorta a cuadrado, se centra en una máscara circular, se convierte a escala de grises y se realza el contraste.
2. **Clavos**: se distribuyen `N` clavos equiespaciados sobre una circunferencia.
3. **Algoritmo voraz**: en cada paso se evalúa el beneficio (reducción del error cuadrático medio) de trazar una línea desde el clavo actual hasta cada uno de los demás, y se elige la que más mejora la imagen. La secuencia es continua: cada línea empieza donde terminó la anterior.
4. **Simulación**: el resultado se acumula en un lienzo con opacidad `alpha` por línea, reproduciendo el efecto de superponer hilos.

## Requisitos

- Python 3.8+
- PyQt5
- OpenCV
- NumPy

```bash
pip install PyQt5 opencv-python numpy
```

## Uso

1. Genera el archivo de interfaz (solo si modificas `mainwindow.ui`):

```bash
pyuic5 mainwindow.ui -o ui_mainwindow.py
```

2. Ejecuta la aplicación:

```bash
python main.py
```

3. Pulsa **Load** para cargar una imagen, ajusta los parámetros y pulsa **Generate**.

## Parámetros

| Parámetro | Descripción | Rango típico |
|---|---|---|
| **Nails** | Número de clavos en la circunferencia | 120–300 |
| **Lines** | Número máximo de hilos a trazar | 2000–12000 |
| **Line Width** | Grosor de cada línea en px | 1–3 |
| **Alpha** | Opacidad acumulada por línea | 0.03–0.15 |
| **Penalty** | Penalización por repetir un segmento | 0.0–2.0 |
| **Invert** | Invierte la imagen (hilo oscuro sobre claro) | — |

**Regla práctica**: `Lines × Alpha` controla el tono final. Más líneas con menos `alpha` = más detalle sin saturar.

## Salida

- **Simulación** en la vista derecha.
- **`secuencia.csv`**: lista de pasos `paso,from,to`.
- **Secuencia de clavos** en el panel de texto: `0,88,6,45,...`, lista para seguir en físico.

## Consejos

- Funciona mejor con imágenes de **formas claras sobre fondo oscuro** (rostros, logos, siluetas).
- Empieza con valores bajos para probar rápido: `Nails=120`, `Lines=1500`, `Alpha=0.15`.
- Si el resultado sale muy gris, sube `Lines` o `Alpha`.
- Si sale "quemado" (todo blanco), baja `Alpha` y sube `Lines`.
- El realce de contraste ayuda mucho con imágenes planas o de bajo contraste.

## Estructura del proyecto

```
.
├── main.py              # lógica e interfaz
├── mainwindow.ui        # diseño en Qt Designer
├── ui_mainwindow.py     # generado por pyuic5
├── captura.png          # captura de ejemplo
└── README.md
```

## Licencia

MIT
