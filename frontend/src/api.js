import axios from "axios"

const API_URL = "https://suddsight.onrender.com"

export const getCounties = () => axios.get(API_URL + "/counties").then(r => r.data)

export const predict = (payload) => axios.post(API_URL + "/predict", payload).then(r => r.data)

export const getHistory = () => axios.get(API_URL + "/history").then(r => r.data)