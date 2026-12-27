# String Art Generator

Generador de arte con hilo y clavos (string art) a partir de una imagen. 
Calcula la secuencia de líneas que mejor reproduce la imagen objetivo usando 
un algoritmo voraz (greedy) y simula el resultado acumulando líneas con 
opacidad baja, como si fueran hilos reales.

## Captura

![Simulación](captura.png)

## Cómo funciona

1. **Preprocesado**: la imagen se recorta a cuadrado, se centra en una máscara 
   circular y se convierte a escala de grises normalizada.
2. **Clavos**: se distribuyen `N` clavos equiespaciados sobre una circunferencia.
3. **Algoritmo voraz**: en cada paso se evalúa el beneficio (reducción del error 
   cuadrático medio) de trazar una línea desde el clavo actual hasta cada uno de 
   los demás, y se elige la que más mejora la imagen. La secuencia es continua: 
   cada línea empieza donde terminó la anterior.
4. **Simulación**: el resultado se acumula en un lienzo con opacidad `alpha` por 
   línea, reproduciendo el efecto de superponer hilos.

## Requisitos

- Python 3.8+
- PyQt5
- OpenCV
- NumPy

```bash
pip install PyQt5 opencv-python numpy
