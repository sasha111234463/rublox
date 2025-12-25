let blocks = [];

function addBlock() {
    const block = document.createElement('div');
    block.className = 'block';
    block.style.position = 'absolute';
    block.style.width = '50px';
    block.style.height = '50px';
    block.style.backgroundColor = 'red';
    block.style.left = '100px';
    block.style.top = '100px';

    // Перетаскивание
    block.addEventListener('mousedown', startDrag);
    block.addEventListener('mouseup', endDrag);

    document.getElementById('mapCanvas').appendChild(block);
    blocks.push(block);
}

function startDrag(e) {
    e.preventDefault();
    const block = e.target;
    const offsetX = e.clientX - block.getBoundingClientRect().left;
    const offsetY = e.clientY - block.getBoundingClientRect().top;

    function move(e) {
        block.style.left = (e.clientX - offsetX) + 'px';
        block.style.top = (e.clientY - offsetY) + 'px';
    }

    function stop() {
        document.removeEventListener('mousemove', move);
        document.removeEventListener('mouseup', stop);
    }

    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', stop);
}

function endDrag() {}

// Сохранение карты
document.getElementById('gameForm').addEventListener('submit', function(e) {
    e.preventDefault();

    const title = document.getElementById('title').value;
    const description = document.getElementById('description').value;

    const mapData = blocks.map(block => ({
        x: parseInt(block.style.left),
        y: parseInt(block.style.top),
        width: parseInt(block.style.width),
        height: parseInt(block.style.height),
        color: block.style.backgroundColor
    }));

    fetch('/save_game', {
        method: 'POST',
        body: new FormData(document.getElementById('gameForm')),
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('statusMessage').textContent = data.message;
        if (data.game_id) {
            setTimeout(() => {
                window.location.href = `/play/${data.game_id}`;
            }, 1500);
        }
    });
});
