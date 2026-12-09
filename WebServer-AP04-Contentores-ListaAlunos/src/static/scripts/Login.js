function ConfirmaLogin(){
    document.addEventListener("DOMContentLoaded", ()=>{
         const email= document.getElementById("email");
         const pass = document.getElementById("password");
        const regexEmail= /^[a-zA-Z0-9]+([._+-][a-zA-Z0-9]+)*@gmail\.com/;
        
      email.addEventListener("blur", () => {
        const valorEmail = email.value.trim();
        if (!regexEmail.test(valorEmail)) {
            email.classList.remove("valido");
            email.classList.add("invalido");
        } else {
            email.classList.remove("invalido");
            email.classList.add("valido");
        }
    });

    pass.addEventListener("blur", () => {
        if (pass.value.trim()) {
            pass.classList.remove("valido");
            pass.classList.add("invalido");
        } else {
            pass.classList.remove("invalido");
            pass.classList.add("valido");
        }
    });
});
   
}

ConfirmaLogin();