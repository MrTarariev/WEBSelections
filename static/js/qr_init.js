document.addEventListener('DOMContentLoaded', () => {
    const qrElement = document.getElementById("qrcode");

    if (qrElement) {
        // Забираем URL из дата-атрибута, который мы пропишем в HTML
        const urlToEncode = qrElement.getAttribute('data-url');

        new QRCode(qrElement, {
            text: urlToEncode + "/vote",
            width: 128,
            height: 128,
            colorDark : "#000000",
            colorLight : "#ffffff",
            correctLevel : QRCode.CorrectLevel.H
        });
    }
});