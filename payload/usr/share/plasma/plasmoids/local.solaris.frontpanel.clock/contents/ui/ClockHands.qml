import QtQuick

Canvas {
    id: hands
    required property date time

    onTimeChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    // The original CDE face is 48 px across, with an 8 px inset. Clock.c
    // draws two filled triangular hands, each one pixel beyond its fill.
    function drawHand(ctx, length, fraction): void {
        const angle = 2 * Math.PI * fraction;
        const sin = Math.sin(angle);
        const cos = Math.cos(angle);
        const halfWidth = 1;
        ctx.beginPath();
        ctx.moveTo(24 + Math.round(length * sin), 24 - Math.round(length * cos));
        ctx.lineTo(24 - Math.round(halfWidth * (sin + cos)), 24 + Math.round(halfWidth * (cos - sin)));
        ctx.lineTo(24 - Math.round(halfWidth * (sin - cos)), 24 + Math.round(halfWidth * (cos + sin)));
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
    }

    onPaint: {
        const ctx = getContext("2d");
        ctx.reset();
        ctx.scale(width / 48, height / 48);
        ctx.fillStyle = "#dedee7";
        ctx.strokeStyle = "#dedee7";
        ctx.lineWidth = 1;

        const minutes = time.getMinutes() / 60;
        drawHand(ctx, 15, minutes);
        drawHand(ctx, 10, (time.getHours() % 12 + minutes) / 12);
    }
}
