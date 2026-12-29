let options = [];
let guesses = [];
var SecretWord = "";
const BoardArray = Array.from({ length: 6 }, () =>
    Array.from({ length: 5 }, () => "")
);

// Load wordlists from the Python/Neon backend when the page loads
async function loadWordlists() {
    try {
        const res = await fetch("/api/words");
        if (res.status === 401) {
            window.location.href = "/login";
            return;
        }
        const data = await res.json();
        options = data.options || [];
        guesses = data.guesses || [];

        const wordInput = document.getElementById("word");
        if (wordInput) wordInput.disabled = false;
        const status = document.getElementById("loading-status");
        if (status) status.innerText = "";
    } catch (err) {
        const status = document.getElementById("loading-status");
        if (status) status.innerText = "Error loading wordlists from server.";
    }
}

window.addEventListener("DOMContentLoaded", loadWordlists);

async function logout() {
    await fetch("/api/logout", { method: "POST" });
    window.location.href = "/login";
}

function GetSecret(pressedkey) {
    if (pressedkey.key == 'Enter') {
        SecretWord = document.getElementById('word').value.toLowerCase();
        if (options.includes(SecretWord)) GenerateBoard();
        else alert('invalid word');
    }
}

function GenerateBoard() {
    document.getElementById('letterlist').classList.remove('keyboard');
    var id = 0;
    var text = "";
    for (var i = 0; i < 6; i++) {
        for (var n = 0; n < 5; n++) {
            const disabled = i === 0 ? "" : "disabled";
            text += `<input type='text' maxlength='1' id='${id}' ${disabled} onkeydown='HandleInput(event,this);' />`;
            id++;
        }
        text += "<br />";
    }
    text += " <br /> <button class='hint' onclick='Hints();'> Hints </button> ";
    document.getElementById("input").innerHTML = text;
}

function HandleInput(pressed, tile) {
    var Row = Math.floor(Number(tile.id) / 5);
    var Col = Number(tile.id) % 5;
    if (pressed.key == 'Backspace') {
        if (tile.value == "" && Col != 0) {
            pressed.preventDefault();
            document.getElementById(Number(tile.id) - 1).focus();
        }
        else if (tile.value != "") {
            BoardArray[Row][Col] = "";
        }
    }
    else if (/^[a-z]$/i.test(pressed.key)) {
        pressed.preventDefault();
        tile.value = pressed.key.toLowerCase();
        BoardArray[Row][Col] = tile.value;
        if (Col < 4) document.getElementById(Number(tile.id) + 1).focus();
    }
    else if (pressed.key == 'Enter') {
        var FullRow = true;
        var CurrentWord = "";
        for (var i = 0; i < 5; i++) {
            if (BoardArray[Row][i] == "") FullRow = false;
            CurrentWord += BoardArray[Row][i];
        }
        if (FullRow && guesses.includes(CurrentWord)) {
            for (var i = 0; i < 5; i++) {
                document.getElementById(Row * 5 + i).disabled = true;
                if (Row == 5) continue;
                document.getElementById((Row + 1) * 5 + i).disabled = false;
            }
            Colors(Row);
            if (CurrentWord == SecretWord) {
                Win();
                return;
            }
            else if (Row == 5) {
                lose();
                return;
            }
            if (Row != 5) document.getElementById((Row + 1) * 5).focus();
        }
        else alert("please input a valid 5 letter word");
    }
}

function Colors(Row) {
    for (var i = 0; i < 5; i++) {
        var InputLetter = BoardArray[Row][i];
        var SecretLetter = SecretWord[i];
        if (InputLetter == SecretLetter) {
            document.getElementById(Row * 5 + i).style.backgroundColor = "green";
            document.getElementById(InputLetter).style.backgroundColor = "green";
        }
        else if (SecretWord.includes(InputLetter)) {
            var occurence = 0;
            for (var w = 0; w <= i; w++) {
                if (BoardArray[Row][w] == InputLetter)
                    occurence++;
            }
            if (occurence > SecretWord.split(InputLetter).length - 1) {
                document.getElementById(Row * 5 + i).style.backgroundColor = "purple";
            }
            else {
                document.getElementById(Row * 5 + i).style.backgroundColor = "orange";
                if (document.getElementById(InputLetter).style.backgroundColor != "green")
                    document.getElementById(InputLetter).style.backgroundColor = "orange";
            }
        }
        else {
            document.getElementById(Row * 5 + i).style.backgroundColor = "red";
            document.getElementById(InputLetter).style.backgroundColor = "red";
        }
    }
}

function Win() {
    document.getElementById('letterlist').classList.add('keyboard');
    document.getElementById("input").innerHTML = `congrats, you won, the word was: <br /><br /><br /><table><td><strong>${SecretWord[0]}</strong></td><td><strong>${SecretWord[1]}</strong></td><td><strong>${SecretWord[2]}</strong></td><td><strong>${SecretWord[3]}</strong></td><td><strong>${SecretWord[4]}</strong></td></table><br /><br /><br /><br /><button onclick='Restart();'> click here to restart</button>`;
}

function lose() {
    document.getElementById('letterlist').classList.add('keyboard');
    document.getElementById("input").innerHTML = `better luck next time, the word was: <br /><br /><br /><table><td><strong>${SecretWord[0]}</strong></td><td><strong>${SecretWord[1]}</strong></td><td><strong>${SecretWord[2]}</strong></td><td><strong>${SecretWord[3]}</strong></td><td><strong>${SecretWord[4]}</strong></td></table><br /><br /><br /><br /><button onclick='Restart();'> click here to restart</button>`;
}

function Hints() {
    const randomletternumber = Math.floor(Math.random() * 5);
    alert(`the letter ${SecretWord[randomletternumber]} appears in the word`);
}

function Restart() {
    location.reload(true);
}

function Openmenu() {
    document.getElementById("menu").classList.add("open");
}

function Closemenu() {
    document.getElementById("menu").classList.remove("open");
}
