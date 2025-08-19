let timer = 60;
const countdownElement = document.getElementById("countdown");
const resendBtn = document.getElementById("resendBtn");

function startCountdown() {
    resendBtn.disabled = true;
    const countdown = setInterval(() => {
        if (timer > 0) {
            countdownElement.innerText = `Resend in ${timer--}s`;
        } else {
            clearInterval(countdown);
            resendBtn.disabled = false;
            countdownElement.innerText = "You can resend now";
        }
    }, 1000);
}

resendBtn.addEventListener("click", () => {
    fetch("/resend-otp", { method: "POST" })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                timer = 60;
                startCountdown();
            } else {
                alert(data.message);
            }
        });
});

startCountdown();