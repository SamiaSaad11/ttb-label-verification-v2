const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function handleResponse(response) {
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch {
      // response body wasn't JSON; keep the generic message
    }
    throw new Error(message);
  }
  return response.json();
}

export async function verifyLabel({
  imageFile,
  beverageType,
  brandName,
  classType,
  alcoholContent,
  netContents,
  countryOfOrigin,
  producerNameAddress,
}) {
  const form = new FormData();
  form.append("image", imageFile);
  form.append("beverage_type", beverageType);
  form.append("brand_name", brandName);
  form.append("class_type", classType);
  form.append("alcohol_content", alcoholContent);
  form.append("net_contents", netContents);
  if (countryOfOrigin) form.append("country_of_origin", countryOfOrigin);
  if (producerNameAddress) form.append("producer_name_address", producerNameAddress);

  const response = await fetch(`${API_BASE_URL}/api/verify`, { method: "POST", body: form });
  return handleResponse(response);
}

export async function verifyBatch({ manifestFile, imageFiles }) {
  const form = new FormData();
  form.append("manifest", manifestFile);
  for (const file of imageFiles) {
    form.append("files", file);
  }

  const response = await fetch(`${API_BASE_URL}/api/verify/batch`, { method: "POST", body: form });
  return handleResponse(response);
}

export async function fetchConfig() {
  const response = await fetch(`${API_BASE_URL}/api/config`);
  return handleResponse(response);
}
