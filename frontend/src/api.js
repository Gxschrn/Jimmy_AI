export async function generateMessage(prompt) {
  const response = await fetch("http://localhost:5000/api/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt }),
  });

  const data = await response.json();

  // ambil text dari candidates[0].content.parts[0].text
  if (data.candidates && data.candidates[0]?.content?.parts?.length) {
    return data.candidates[0].content.parts.map((p) => p.text).join(" ");
  }

  // fallback jika response kosong
  return "Maaf, tidak ada jawaban dari server.";
}
